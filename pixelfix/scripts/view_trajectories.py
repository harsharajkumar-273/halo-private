"""Static HTML viewer for eval records (runs/eval/records.jsonl) -> one self-contained page.

    .venv/bin/python scripts/view_trajectories.py runs/eval/records.jsonl --out runs/eval/viewer.html
    .venv/bin/python scripts/view_trajectories.py rl_fixed=runs/eval_fixed/records.jsonl \
        rl_sampled=runs/eval_sampled/records.jsonl --out runs/compare/viewer.html   # side by side
    PIXELFIX_CHANNEL=chrome .venv/bin/python scripts/view_trajectories.py runs/eval/records.jsonl --screens

Per episode: outcome (train vs held-out, fix vs preservation), audit flags, the CSS diff the agent
made against the buggy page, the full transcript, and with --screens before/after screenshots at the
report width plus the held-out width where the repair fared worst. Filter by mode / class / outcome.
"""

import argparse
import base64
import difflib
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

CSS = """
body{font:14px/1.45 system-ui,sans-serif;margin:0;color:#111827;background:#f8fafc}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #e5e7eb;padding:10px 16px;display:flex;gap:12px;flex-wrap:wrap;align-items:center;z-index:2}
header h1{font-size:16px;margin:0 12px 0 0} select,input{padding:4px 6px}
.stats{color:#4b5563}
main{padding:12px 16px;max-width:1200px;margin:0 auto}
details.ep{background:#fff;border:1px solid #e5e7eb;border-radius:8px;margin:8px 0}
details.ep>summary{cursor:pointer;padding:8px 12px;display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.b{display:inline-block;padding:1px 7px;border-radius:999px;font-size:12px;background:#e5e7eb}
.ok{background:#dcfce7;color:#166534}.no{background:#fee2e2;color:#991b1b}.warn{background:#fef3c7;color:#92400e}
.body{padding:0 12px 12px}
pre{white-space:pre-wrap;word-break:break-word;background:#f3f4f6;padding:8px;border-radius:6px;max-height:420px;overflow:auto;font-size:12px}
.add{color:#166534}.del{color:#991b1b}
.turn{border-left:3px solid #c7d2fe;padding-left:8px;margin:8px 0}
.shots{display:flex;gap:12px;flex-wrap:wrap}.shots figure{margin:0}.shots img{max-width:360px;border:1px solid #e5e7eb}
"""

JS = """
const q=s=>document.querySelectorAll(s);
function apply(){const m=document.getElementById('fm').value,c=document.getElementById('fc').value,
o=document.getElementById('fo').value,t=document.getElementById('ft').value.toLowerCase(),
dg=document.getElementById('fd')&&document.getElementById('fd').checked;let n=0;
q('details.ep').forEach(d=>{const ok=(!m||d.dataset.mode==m)&&(!c||d.dataset.cls==c)&&(!o||d.dataset.out==o)&&(!t||d.dataset.id.includes(t))&&(!dg||d.dataset.dis=='1');
d.style.display=ok?'':'none';n+=ok});document.getElementById('shown').textContent=n;}
q('select,input').forEach(e=>e.addEventListener('input',apply));apply();
"""


def esc(s) -> str:
    return html.escape(str(s))


def badge(label: str, ok) -> str:
    cls = "ok" if ok is True else "no" if ok is False else "warn"
    return f'<span class="b {cls}">{esc(label)}</span>'


def outcome(r: dict) -> str:
    if r["heldout_success"]:
        return "robust"
    if r["train_success"]:
        return "overfit"  # passes the conditions the reward checks, fails held-out ones
    if r.get("essential_fail"):
        return "destructive"
    return "failed"


def css_diff(before: str, after: str) -> str:
    lines = list(difflib.unified_diff(before.splitlines(), after.splitlines(), "buggy", "agent", lineterm="", n=2))
    if not lines:
        return "<pre>(no change)</pre>"
    out = []
    for l in lines:
        cls = "add" if l.startswith("+") and not l.startswith("+++") else "del" if l.startswith("-") and not l.startswith("---") else ""
        out.append(f'<span class="{cls}">{esc(l)}</span>')
    return "<pre>" + "\n".join(out) + "</pre>"


def screenshots(r: dict, renderer, task) -> str:
    from pixelfix import conditions as C
    from pixelfix.checks import evaluate
    rep = C.Condition.from_key(r["report_condition"])
    worst, worst_bad = None, -1
    for k in task.conditions["eval"]:
        c = C.Condition.from_key(k)
        bad = sum(not x.ok for x in evaluate(renderer.snapshot(r["final_files"], c, task.long_text, task.toggles), task.contract))
        if bad > worst_bad:
            worst, worst_bad = c, bad
    figs = []
    for label, files, cond in (("buggy @ report", r["mutated_files"], rep), ("agent @ report", r["final_files"], rep),
                               (f"agent @ worst held-out ({worst_bad} failing)", r["final_files"], worst)):
        png = renderer.screenshot(files, cond, task.long_text, task.toggles)
        figs.append(f'<figure><img src="data:image/png;base64,{base64.b64encode(png).decode()}">'
                    f"<figcaption>{esc(label)} {esc(cond.key)}</figcaption></figure>")
    return '<div class="shots">' + "".join(figs) + "</div>"


def episode(r: dict, shots: str = "", disagree: bool = False) -> str:
    out = outcome(r)
    flags = [k for k, v in (r.get("audit") or {}).items() if v]
    head = (f'<summary><b>{esc(r["task_id"])}</b> {badge(r["mode"], None)} {badge(r["bug_class"], None)} '
            f'{badge(out, out == "robust")} {badge("train " + ("✓" if r["train_success"] else "✗"), r["train_success"])} '
            f'{badge("held-out " + ("✓" if r["heldout_success"] else "✗"), r["heldout_success"])} '
            f'{badge("fix", r["heldout_fix"])} {badge("preserve", r["heldout_preservation"])} '
            + "".join(badge(f, None) for f in flags)
            + (badge("API error", False) if r.get("api_error") else "") + "</summary>")
    turns = []
    for i, t in enumerate(r.get("transcript", []), 1):
        img = f" [+{t['images']} screenshot]" if t.get("images") else ""
        turns.append(f'<div class="turn"><b>turn {i}</b><pre>{esc(t["action"])}</pre>'
                     f'<b>observation{img}</b><pre>{esc(t["observation"])}</pre></div>')
    before = (r.get("mutated_files") or {}).get("styles.css", "")
    after = (r.get("final_files") or {}).get("styles.css", "")
    html_changed = (r.get("mutated_files") or {}).get("index.html") != (r.get("final_files") or {}).get("index.html")
    body = (f'<div class="body"><p><b>Report:</b> {esc(r.get("report", ""))} <i>({esc(r.get("report_condition", ""))}, '
            f'mutation {esc(r.get("mutation", ""))}, renders {r["renders_used"]}, turns {r.get("turns", "?")})</i></p>'
            + (f'<p class="no">API error: {esc(r["api_error"])}</p>' if r.get("api_error") else "")
            + shots + "<h4>styles.css diff (buggy → agent)</h4>" + css_diff(before, after)
            + ("<p><b>index.html was edited.</b></p>" + css_diff((r.get("mutated_files") or {}).get("index.html", ""),
                                                               (r.get("final_files") or {}).get("index.html", ""))
               if html_changed else "")
            + "<h4>Transcript</h4>" + "".join(turns) + "</div>")
    return (f'<details class="ep" data-mode="{esc(r["mode"])}" data-cls="{esc(r["bug_class"])}" data-out="{out}" '
            f'data-dis="{int(disagree)}" '
            f'data-id="{esc(r["task_id"].lower())}">{head}{body}</details>')


def page(records: list[dict], blocks: list[str], title: str, multi: bool = False) -> str:
    modes = sorted({r["mode"] for r in records})
    classes = sorted({r["bug_class"] for r in records})
    opts = lambda vals: "".join(f'<option value="{esc(v)}">{esc(v)}</option>' for v in vals)  # noqa: E731
    stats = []
    for m in modes:
        rs = [r for r in records if r["mode"] == m]
        h = sum(r["heldout_success"] for r in rs) / len(rs)
        t = sum(r["train_success"] for r in rs) / len(rs)
        stats.append(f"{m}: held-out {h:.0%}, train {t:.0%} (n={len(rs)})")
    return (f"<!doctype html><html><head><meta charset='utf-8'><title>{esc(title)}</title><style>{CSS}</style></head><body>"
            f"<header><h1>{esc(title)}</h1>"
            f"<select id='fm'><option value=''>all modes</option>{opts(modes)}</select>"
            f"<select id='fc'><option value=''>all classes</option>{opts(classes)}</select>"
            f"<select id='fo'><option value=''>all outcomes</option>{opts(['robust', 'overfit', 'destructive', 'failed'])}</select>"
            f"<input id='ft' placeholder='task id contains…'>"
            + ("<label><input type='checkbox' id='fd'> only tasks where runs disagree</label>" if multi else "")
            + 
            f"<span class='stats'><span id='shown'></span> shown · {esc(' · '.join(stats))}</span></header>"
            f"<main>{''.join(blocks)}</main><script>{JS}</script></body></html>")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("records", nargs="+", help="records.jsonl, or LABEL=records.jsonl for several runs side by side")
    ap.add_argument("--out", default=None)
    ap.add_argument("--tasks", default=str(ROOT / "data" / "bench" / "eval.jsonl"), help="task file (for --screens)")
    ap.add_argument("--screens", action="store_true", help="render before/after screenshots (needs a browser)")
    ap.add_argument("--title", default="PixelFix trajectories")
    a = ap.parse_args()
    records, multi = [], len(a.records) > 1
    for spec in a.records:
        label, _, path = spec.rpartition("=") if "=" in spec else ("", "", spec)
        for l in Path(path).read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                if multi:
                    r["mode"] = f"{label or Path(path).parent.name}:{r['mode']}"
                records.append(r)
    # sort so each task's runs sit next to each other; flag tasks whose held-out outcome differs across runs
    records.sort(key=lambda r: (r["task_id"], r["mode"]))
    outcomes: dict = {}
    for r in records:
        outcomes.setdefault((r["task_id"], r["mode"].split(":")[-1]), set()).add(outcome(r))
    dis = lambda r: multi and len(outcomes[(r["task_id"], r["mode"].split(":")[-1])]) > 1  # noqa: E731
    first = a.records[0].rpartition("=")[2]
    out = Path(a.out) if a.out else Path(first).with_name("viewer.html")
    if a.screens:
        from pixelfix.render_server import make_renderer
        from pixelfix.tasks import read_jsonl
        tasks = {t.task_id: t for p in {a.tasks, str(ROOT / "data" / "bench" / "train.jsonl"),
                                         str(ROOT / "data" / "realworld" / "bench" / "eval.jsonl")}
                 if Path(p).exists() for t in read_jsonl(Path(p))}
        with make_renderer() as rd:
            blocks = [episode(r, screenshots(r, rd, tasks[r["task_id"]]) if r["task_id"] in tasks else "", dis(r))
                      for r in records]
    else:
        blocks = [episode(r, disagree=dis(r)) for r in records]
    out.write_text(page(records, blocks, a.title, multi))
    print(f"wrote {out} ({len(records)} episodes)")


if __name__ == "__main__":
    main()
