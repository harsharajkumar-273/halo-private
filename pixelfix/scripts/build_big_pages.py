"""Bigger, multi-section pages: stitch N templates of the SAME split into one page.

    PIXELFIX_CHANNEL=chrome .venv/bin/python scripts/build_big_pages.py --out data/big_templates
Writes data/big_templates/{train,eval}/<id>/{index.html,styles.css,meta.json}. Each section's CSS is
scoped to its section (.pf-sN prefix; body/html/* rules move onto the section) and its tracked ids,
toggles and overlap groups are prefixed sN_, so the stitched page is the sections side by side, not a
CSS collision. Held-out big pages use held-out templates only (data/split.json), so nothing leaks.
Why: base Gemma solves most bugs on one small component; on a page with three components and 3-4
bugs it has to find the broken parts first.
"""

import argparse
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from seed_templates import HEAD, TOGGLE_JS  # noqa: E402

_RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")
_ROOTISH = re.compile(r"^(?:html|body|:root)\b")


def scope_selector(sel: str, scope: str) -> str:
    out = []
    for part in sel.split(","):
        p = part.strip()
        if not p:
            continue
        if re.fullmatch(r"(?:from|to|\d+(?:\.\d+)?%)", p):  # keyframe steps
            return sel
        if p == "*" or p.startswith("*"):
            out.append(f"{scope} {p}, {scope}")
        elif _ROOTISH.match(p):
            out.append(_ROOTISH.sub(scope, p, count=1))
        else:
            out.append(f"{scope} {p}")
    return ", ".join(out)


def scope_css(css: str, scope: str) -> str:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)

    def rep(m):
        head, body = m.group(1), m.group(2)
        lead = re.match(r"\s*", head).group(0)
        sel = head.strip()
        if sel.startswith("@"):
            return m.group(0)
        return f"{lead}{scope_selector(sel, scope)} {{{body}}}"
    return _RULE.sub(rep, css)


def body_of(html: str) -> str:
    b = html.split("<body>", 1)[1].split("</body>", 1)[0]
    return re.sub(r"<script>.*?</script>", "", b, flags=re.S).strip()


def prefix_ids(html: str, pre: str) -> str:
    return re.sub(r'(data-pf-(?:id|toggle|noovl))="([^"]+)"', lambda m: f'{m.group(1)}="{pre}{m.group(2)}"', html)


def stitch(parts: list[tuple[str, dict]]) -> dict:
    bodies, csses = [], ["* { box-sizing: border-box; }\nbody { margin: 0; font-family: system-ui, sans-serif; color: #111827; }\n"
                         ".pf-page { display: flex; flex-direction: column; gap: 24px; padding: 0 0 24px; }\n"]
    for i, (_, files) in enumerate(parts):
        scope = f".pf-s{i}"
        bodies.append(f'<section class="pf-s{i}">\n{prefix_ids(body_of(files["index.html"]), f"s{i}_")}\n</section>')
        csses.append(f"/* section {i} */\n" + scope_css(files["styles.css"], scope).strip() + "\n")
    html = HEAD + '<main class="pf-page">\n' + "\n".join(bodies) + "\n</main>\n" + TOGGLE_JS + "\n</body>\n</html>\n"
    return {"index.html": html, "styles.css": "\n".join(csses)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", default=str(ROOT / "data" / "templates"))
    ap.add_argument("--split-file", default=str(ROOT / "data" / "split.json"))
    ap.add_argument("--out", default=str(ROOT / "data" / "big_templates"))
    ap.add_argument("--sections", type=int, default=3)
    ap.add_argument("--pages", default="train=40,eval=16")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    split = json.loads(Path(a.split_file).read_text())
    want = dict((k, int(v)) for k, v in (x.split("=") for x in a.pages.split(",")))
    tdir = Path(a.templates)
    for side, n in want.items():
        names = [t for t in split[side] if (tdir / t / "index.html").exists()]
        rng = random.Random(f"{a.seed}:{side}")
        seen, made = set(), 0
        while made < n and len(seen) < 10 * n:
            combo = tuple(sorted(rng.sample(names, a.sections)))
            if combo in seen:
                continue
            seen.add(combo)
            parts = [(t, {f: (tdir / t / f).read_text() for f in ("index.html", "styles.css")}) for t in combo]
            files = stitch(parts)
            pid = "big_" + "+".join(combo)
            d = Path(a.out) / side / pid
            d.mkdir(parents=True, exist_ok=True)
            for f, v in files.items():
                (d / f).write_text(v)
            (d / "meta.json").write_text(json.dumps({"sections": list(combo), "split": side}, indent=2))
            made += 1
        print(side, made, "pages")


if __name__ == "__main__":
    main()
