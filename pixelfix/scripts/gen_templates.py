"""Synthetic TRAINING pages: an LLM writes page templates, the browser decides which ones are kept.

    export GEN_BASE_URL=https://api.tokenfactory.nebius.com/v1 GEN_API_KEY=... GEN_MODEL=<model id>
    PIXELFIX_CHANNEL=chrome .venv/bin/python scripts/gen_templates.py --n 300 --seed 1 --workers 6

Pipeline (every decision is logged to <out>/_log.jsonl with a reason, for the data card):
  1. sample a spec: component x layout pattern x responsive strategy x toggle x content style
     (component kinds that name a held-out template are excluded)
  2. the model writes a <body> fragment + stylesheet in our tracking format (two few-shot examples
     from TRAINING templates); our code adds the fixed <head> and toggle script, strips every other
     script, external URL and image, and drops data-pf-long from non-leaf elements
  3. browser filter: the page must pass its own contract under every condition (20-50 renders),
     have >= MIN_INVARIANTS layout invariants, and yield at least one verified bug
  4. contamination filter: character 8-gram Jaccard vs every held-out page (bench eval + real-world)
     must be < EVAL_SIM; vs training and already generated pages < DUP_SIM (diversity)
Kept pages go to <out>/<id>/{index.html, styles.css, meta.json}. They are TRAINING-ONLY: build them
with scripts/build_bench.py --templates <out> --out data/gen_bench --all-train.
"""

import argparse
import json
import os
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from contamination import jacc, norm, shingles  # noqa: E402
from eval_checkpoint import chat  # noqa: E402
from pixelfix.render_server import make_renderer  # noqa: E402
from pixelfix.tasks import build_template_tasks, load_template  # noqa: E402
from seed_templates import BASE_CSS, HEAD, TOGGLE_JS  # noqa: E402

MIN_TRACKED, MIN_INVARIANTS = 5, 6
EVAL_SIM, DUP_SIM = 0.5, 0.8
REJECT_KINDS = ("api_error", "parse_fail", "tracking", "toggle target", "too similar to held-out", "duplicate",
                "fails its own contract", "only", "no verified bug")
FEWSHOT = ("settings_side", "cart_summary")  # TRAINING templates only

COMPONENTS = [
    "account switcher", "activity feed", "address form", "announcement bar", "app launcher grid",
    "article byline", "audio playlist", "avatar group", "badge list", "billing history list",
    "booking widget", "bottom tab bar", "calendar month header", "call-to-action strip", "category chips",
    "changelog entry", "checkout steps summary", "code snippet card", "color swatch picker", "command palette",
    "contact card", "coupon box", "course card", "dashboard header", "date range picker header",
    "delivery options", "device list", "document toolbar", "empty state", "event card", "expense row",
    "file browser row", "filter sidebar", "flight result", "footer link columns", "gallery caption",
    "help center search", "hotel room card", "image comparison caption", "integration tile", "issue tracker row",
    "job posting card", "keyboard shortcut list", "language selector", "leaderboard", "license summary",
    "map location card", "media upload queue", "meeting card", "menu with prices", "message composer",
    "music album header", "nutrition label", "onboarding checklist", "order history row", "package tracking",
    "password strength panel", "payment method list", "permissions table row", "photo metadata panel",
    "podcast episode row", "poll results", "progress tracker", "promo banner", "quote block", "rating summary",
    "recipe card", "release notes", "repository header", "reservation summary", "review card",
    "role selector", "seat picker legend", "server status list", "shipping estimate", "skill tags",
    "social share bar", "sponsor logos row", "storage usage meter", "subscription manager", "support ticket",
    "task card", "team member row", "ticket stub", "tip calculator", "to-do list", "tooltip legend",
    "transaction list", "travel itinerary", "trial expiry notice", "upgrade prompt", "usage chart legend",
    "user directory row", "vote widget", "wallet balance card", "webinar registration", "wishlist row",
    "workspace switcher", "zip code lookup",
]
LAYOUTS = ["a flex row that wraps", "a CSS grid with auto-fit columns", "a two-column split", "a vertical stack",
           "a header + content + actions bar", "a sidebar + main area", "a horizontally scrolling-free chip row",
           "a card with media, body and footer"]
RESPONSIVE = ["mobile-first: one column by default, a @media (min-width: Npx) block switches to a multi-column layout",
              "desktop-first: a multi-column layout by default, a @media (max-width: Npx) block stacks it",
              "fluid: no media queries, intrinsic sizing only (flex-wrap, minmax, min-width: 0)"]
CONTENT = ["short labels", "a mix of short and medium text", "numbers and prices", "names and dates"]

SYSTEM = """You write small, self-contained, production-quality web components for a layout test suite.
Output exactly two fenced code blocks and nothing else: first ```html (only the markup that goes inside
<body>, no <html>/<head>/<body>/<script>/<link>/<img> tags), then ```css (the whole stylesheet).

Rules:
- The layout must be robust: no horizontal scrolling, nothing clipped, overlapping or covered at ANY
  width from 300px to 1600px, with short or long text, and with toggles open or closed.
- Tag 6-20 meaningful elements with data-pf-id="<unique short id>". Siblings that must never overlap
  share data-pf-noovl="<group>". Leaf text elements (no child tags) may carry
  data-pf-long="<a much longer version of their text>".
- Optional: a <button type="button" data-pf-id="..." data-pf-toggle="<id of a hidden element>"> and a
  matching element with that data-pf-id and the hidden attribute. Do not write the script.
- Plain CSS only: class selectors, flexbox/grid, overflow-wrap: anywhere on text, min-width: 0 on
  flex/grid children. No external fonts, URLs, images, animations or !important.
"""


def spec_for(rng: random.Random) -> dict:
    return {"component": rng.choice(COMPONENTS), "layout": rng.choice(LAYOUTS),
            "responsive": rng.choice(RESPONSIVE), "toggle": rng.random() < 0.3, "content": rng.choice(CONTENT)}


def body_of(html: str) -> str:
    m = re.search(r"<body>\n?(.*?)(<script>.*)?</body>", html, re.S)
    return m.group(1).strip() if m else html


def fewshot_messages() -> list[dict]:
    msgs = []
    for name in FEWSHOT:
        f = load_template(ROOT / "data" / "templates" / name)
        css = f["styles.css"].replace(BASE_CSS, "")
        msgs += [{"role": "user", "content": f"Component: {name.replace('_', ' ')}."},
                 {"role": "assistant", "content": f"```html\n{body_of(f['index.html'])}\n```\n```css\n{css.strip()}\n```"}]
    return msgs


def user_prompt(spec: dict) -> str:
    return (f"Component: {spec['component']}. Layout: {spec['layout']}. Responsive strategy: {spec['responsive']}. "
            f"Content: {spec['content']}. " + ("Include one toggle button and the element it shows/hides. "
                                               if spec["toggle"] else "No toggle. ")
            + "Make it look like a real product UI.")


class _LeafCheck(HTMLParser):
    """Collect data-pf-id values of elements that carry data-pf-long but contain child elements."""

    def __init__(self):
        super().__init__()
        self.stack, self.bad = [], set()

    def handle_starttag(self, tag, attrs):
        if self.stack:
            self.stack[-1][1] = True
        a = dict(attrs)
        if tag in ("br", "hr", "input", "img", "meta", "link", "wbr", "source"):
            return
        self.stack.append([a.get("data-pf-id") if "data-pf-long" in a else None, False])

    def handle_endtag(self, tag):
        if self.stack and tag not in ("br", "hr", "input", "img", "meta", "link", "wbr", "source"):
            pid, has_child = self.stack.pop()
            if pid and has_child:
                self.bad.add(pid)


def sanitize(body: str, css: str) -> tuple[dict, list[str]]:
    notes = []
    body2 = re.sub(r"<script.*?</script>|<link[^>]*>|<img[^>]*>|<iframe.*?</iframe>", "", body, flags=re.S | re.I)
    body2 = re.sub(r"\s(src|srcset)=\"[^\"]*\"", "", body2)
    body2 = re.sub(r"href=\"(?!#)[^\"]*\"", 'href="#"', body2)
    body2 = re.sub(r"\son\w+=\"[^\"]*\"", "", body2)  # inline event handlers
    if body2 != body:
        notes.append("stripped scripts/urls/images/handlers")
    css2 = re.sub(r"@import[^;]*;|url\([^)]*\)", "none", css)
    css2 = css2.replace("!important", "")
    if css2 != css:
        notes.append("stripped css imports/urls/!important")
    p = _LeafCheck()
    p.feed(body2)
    for pid in p.bad:
        body2 = re.sub(rf'(data-pf-id="{re.escape(pid)}"[^>]*?)\sdata-pf-long="[^"]*"', r"\1", body2)
        notes.append(f"dropped data-pf-long on non-leaf {pid}")
    html = HEAD + body2.strip() + "\n" + (TOGGLE_JS if "data-pf-toggle=" in body2 else "") + "</body>\n</html>\n"
    if not css2.lstrip().startswith("* { box-sizing"):
        css2 = BASE_CSS + css2.strip() + "\n"
    return {"index.html": html, "styles.css": css2}, notes


def parse(reply: str) -> tuple[str, str] | None:
    h = re.search(r"```html\s*\n(.*?)```", reply, re.S)
    c = re.search(r"```css\s*\n(.*?)```", reply, re.S)
    return (h.group(1).strip(), c.group(1).strip()) if h and c else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20, help="generation attempts")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=str(ROOT / "data" / "gen_templates"))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=0.9)
    ap.add_argument("--max-tokens", type=int, default=3000)
    a = ap.parse_args()
    base_url, model = os.environ["GEN_BASE_URL"], os.environ["GEN_MODEL"]
    api_key = os.environ.get("GEN_API_KEY", "none")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    split = json.loads((ROOT / "data" / "split.json").read_text())
    held = [ROOT / "data" / "templates" / n for n in split["eval"]]
    rw = ROOT / "data" / "realworld" / "templates"
    held += [p for p in sorted(rw.iterdir()) if (p / "index.html").exists()] if rw.exists() else []
    held_sh = [(p.name, shingles(norm(load_template(p)))) for p in held]
    known_sh = [(n, shingles(norm(load_template(ROOT / "data" / "templates" / n)))) for n in split["train"]]
    known_sh += [(p.name, shingles(norm(load_template(p)))) for p in sorted(out.iterdir()) if (p / "index.html").exists()]
    eval_words = {w for n in split["eval"] for w in n.split("_")} - {"card", "row", "grid", "panel", "bar"}
    comps = [c for c in COMPONENTS if not any(w in eval_words for w in c.split())]
    rng = random.Random(a.seed)
    specs = []
    for i in range(a.n):
        s = spec_for(rng)
        s["component"] = rng.choice(comps)
        specs.append((f"gen{a.seed}_{i:04d}", s))
    shots = fewshot_messages()
    lock, local, renderers = threading.Lock(), threading.local(), []
    log_f = open(out / "_log.jsonl", "a")

    def log(rec):
        with lock:
            log_f.write(json.dumps(rec) + "\n")
            log_f.flush()
        print(json.dumps({k: rec[k] for k in ("id", "status", "reason") if k in rec}), flush=True)

    def work(job):
        gid, spec = job
        rec = {"id": gid, "spec": spec, "model": model, "base_url": base_url, "seed": a.seed,
               "temperature": a.temperature, "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
        if (out / gid / "index.html").exists():
            return log({**rec, "status": "skip", "reason": "exists"})
        msgs = [{"role": "system", "content": SYSTEM}] + shots + [{"role": "user", "content": user_prompt(spec)}]
        try:
            reply, usage = chat(msgs, model, base_url, api_key, a.max_tokens, a.temperature)
        except Exception as e:
            return log({**rec, "status": "reject", "reason": f"api_error: {type(e).__name__}"})
        rec["usage"] = usage
        parsed = parse(reply)
        if not parsed:
            return log({**rec, "status": "reject", "reason": "parse_fail"})
        files, notes = sanitize(*parsed)
        rec["sanitize"] = notes
        ids = re.findall(r'data-pf-id="([^"]+)"', files["index.html"])
        if len(ids) < MIN_TRACKED or len(ids) != len(set(ids)):
            return log({**rec, "status": "reject", "reason": f"tracking: {len(ids)} ids, {len(set(ids))} unique"})
        for t in re.findall(r'data-pf-toggle="([^"]+)"', files["index.html"]):
            if f'data-pf-id="{t}"' not in files["index.html"]:
                return log({**rec, "status": "reject", "reason": f"toggle target {t} missing"})
        sh = shingles(norm(files))
        ev = max((jacc(sh, s), n) for n, s in held_sh)
        rec["max_eval_sim"] = [round(ev[0], 3), ev[1]]
        if ev[0] >= EVAL_SIM:
            return log({**rec, "status": "reject", "reason": f"too similar to held-out {ev[1]} ({ev[0]:.2f})"})
        with lock:
            dup = max(((jacc(sh, s), n) for n, s in known_sh), default=(0.0, ""))
        if dup[0] >= DUP_SIM:
            return log({**rec, "status": "reject", "reason": f"duplicate of {dup[1]} ({dup[0]:.2f})"})
        if not hasattr(local, "r"):
            local.r = make_renderer()
            with lock:
                renderers.append(local.r)
        tasks, info = build_template_tasks(local.r, gid, files)
        rec["layout_invariants"], rec["tasks"] = info.get("layout_invariants", 0), len(tasks)
        if info.get("error"):
            return log({**rec, "status": "reject", "reason": "fails its own contract", "detail": info["error"][:300]})
        if info["layout_invariants"] < MIN_INVARIANTS:
            return log({**rec, "status": "reject", "reason": f"only {info['layout_invariants']} layout invariants"})
        if not tasks:
            return log({**rec, "status": "reject", "reason": "no verified bug"})
        with lock:
            dup = max(((jacc(sh, s), n) for n, s in known_sh), default=(0.0, ""))
            if dup[0] >= DUP_SIM:
                return log({**rec, "status": "reject", "reason": f"duplicate of {dup[1]} ({dup[0]:.2f})"})
            known_sh.append((gid, sh))
        (out / gid).mkdir(exist_ok=True)
        for name, text in files.items():
            (out / gid / name).write_text(text)
        meta = {k: rec[k] for k in ("spec", "model", "base_url", "seed", "temperature", "time", "sanitize",
                                    "max_eval_sim", "layout_invariants", "tasks")}
        (out / gid / "meta.json").write_text(json.dumps({**meta, "system_prompt": SYSTEM,
                                                         "user_prompt": user_prompt(spec), "fewshot": list(FEWSHOT)}, indent=1))
        log({**rec, "status": "keep", "reason": f"{info['layout_invariants']} invariants, {len(tasks)} tasks"})

    try:
        with ThreadPoolExecutor(max_workers=a.workers) as pool:
            list(pool.map(work, specs))
    finally:
        for r in renderers:
            r.close()
        log_f.close()
    recs = [json.loads(l) for l in (out / "_log.jsonl").read_text().splitlines() if l.strip()]
    recs = [r for r in recs if r.get("seed") == a.seed and r["status"] != "skip"]
    kept = sum(r["status"] == "keep" for r in recs)
    reasons = {}
    for r in recs:
        if r["status"] == "reject":
            k = next((c for c in REJECT_KINDS if r["reason"].startswith(c)), "other")
            reasons[k] = reasons.get(k, 0) + 1
    tok = {k: sum(int((r.get("usage") or {}).get(k) or 0) for r in recs) for k in ("prompt_tokens", "completion_tokens")}
    print(json.dumps({"attempts": len(recs), "kept": kept, "reject_reasons": reasons, "tokens": tok}, indent=2))


if __name__ == "__main__":
    main()
