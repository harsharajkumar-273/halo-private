"""Local OpenAI-compatible mock model for pipeline smoke tests (no API key, no network).

    .venv/bin/python scripts/mock_model.py --policy oracle --port 8765 &
    EVAL_BASE_URL=http://127.0.0.1:8765/v1 EVAL_MODEL=mock .venv/bin/python scripts/eval_checkpoint.py ...

Policies:
  oracle  - renders once (if the render tool is offered), then writes the ORIGINAL stylesheet back and
            submits. Must score 100% held-out: checks that grading, conditions and plumbing agree.
  noop    - submits without editing. Must score 0%: every task is a real, verified bug.
  overfit - a viewport-keyed hack: the correct stylesheet, with the buggy one re-applied at every width
            EXCEPT the train-fixed widths (375, 1280). Passes the fixed reward, fails held-out widths:
            the failure mode the benchmark exists to measure, so its train-minus-held-out gap must be large.
  gen     - page-generator stand-in (scripts/gen_templates.py): answers, in rotation, with a novel
            component, a near-copy of a held-out page, an unparseable reply, and the novel one again,
            so every filter path (keep, too similar, parse_fail, duplicate) is exercised.
  hide    - adds `display: none` to the first rule of the stylesheet's tracked page. Destructive; must
            be capped by the essential-failure rule.
"""

import argparse
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pixelfix.tasks import read_jsonl  # noqa: E402


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(p.get("text", "") for p in content if isinstance(p, dict))


def tool(name: str, **args) -> str:
    return f"<tool>{json.dumps({'name': name, 'args': args})}</tool>"


class Policy:
    def __init__(self, name: str, originals: dict[str, str]):
        self.name, self.originals = name, originals

    GEN_NOVEL = ("```html\n<div class=\"tix\" data-pf-id=\"tix\">\n"
                 "  <header class=\"tix-h\" data-pf-id=\"head\" data-pf-noovl=\"t\"><h3 data-pf-id=\"title\" "
                 "data-pf-long=\"Quarterly infrastructure review and capacity planning session\">Infra review</h3>"
                 "<span data-pf-id=\"when\">Tue 14:00</span></header>\n"
                 "  <ul class=\"tix-l\" data-pf-id=\"list\" data-pf-noovl=\"t\"><li data-pf-id=\"a1\">Agenda</li>"
                 "<li data-pf-id=\"a2\" data-pf-long=\"Migration of the remaining storage clusters to the new region\">Storage</li>"
                 "<li data-pf-id=\"a3\">Budget</li></ul>\n"
                 "  <button type=\"button\" data-pf-id=\"more\" data-pf-toggle=\"notes\">Notes</button>\n"
                 "  <p data-pf-id=\"notes\" hidden>Bring last quarter's numbers.</p>\n</div>\n```\n"
                 "```css\n.tix { display: grid; gap: 12px; padding: 16px; }\n"
                 ".tix-h { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; min-width: 0; }\n"
                 ".tix-h h3 { margin: 0; overflow-wrap: anywhere; min-width: 0; }\n"
                 ".tix-l { display: flex; flex-wrap: wrap; gap: 8px; margin: 0; padding: 0; list-style: none; min-width: 0; }\n"
                 ".tix-l li { overflow-wrap: anywhere; min-width: 0; }\n"
                 "@media (min-width: 720px) { .tix { grid-template-columns: 1fr 2fr; } }\n```")

    def gen_reply(self, n: int) -> str:
        if n % 4 in (0, 3):
            return self.GEN_NOVEL
        if n % 4 == 1:  # a held-out page: must be rejected by the contamination filter
            f = (ROOT / "data" / "templates" / "newsletter_card")
            html = (f / "index.html").read_text()
            body = html.split("<body>", 1)[1].split("<script>")[0].split("</body>")[0]
            return f"```html\n{body}\n```\n```css\n{(f / 'styles.css').read_text()}\n```"
        return "Sure! Here is a nice component."

    def reply(self, messages: list[dict]) -> str:
        if self.name == "gen":
            self.n_gen = getattr(self, "n_gen", -1) + 1
            return self.gen_reply(self.n_gen)
        system = text_of(messages[0]["content"])
        first = text_of(messages[1]["content"])
        turn = sum(m["role"] == "assistant" for m in messages)
        css = first.split("styles.css:\n", 1)[-1]
        if self.name == "noop":
            return tool("submit", message="no change")
        if turn == 0 and "- render:" in system:
            m = re.search(r"At (\d+)px wide", first)
            return tool("render", width=int(m.group(1)) if m else 375, state="default")
        if turn <= 1:
            if self.name == "oracle":
                fixed = self.originals.get(css.strip())
                if fixed is None:
                    return tool("submit", message="oracle: unknown task")
                return tool("write_file", path="styles.css", content=fixed)
            if self.name == "overfit":
                fixed = self.originals.get(css.strip())
                if fixed is None:
                    return tool("submit", message="overfit: unknown task")
                hack = fixed + "\n@media not all and (width: 375px) {\n@media not all and (width: 1280px) {\n" + css + "\n}\n}\n"
                return tool("write_file", path="styles.css", content=hack)
            if self.name == "hide":
                return tool("write_file", path="styles.css", content=css + "\n[data-pf-id] { display: none; }\n")
        return tool("submit", message="done")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", default="oracle", choices=["oracle", "noop", "hide", "overfit", "gen"])
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--tasks", nargs="+", default=[str(ROOT / "data" / "bench" / "eval.jsonl"),
                                                    str(ROOT / "data" / "bench" / "train.jsonl")])
    a = ap.parse_args()
    originals = {}
    for p in a.tasks:
        if Path(p).exists():
            for t in read_jsonl(Path(p)):
                originals[t.files["styles.css"].strip()] = t.original_files["styles.css"]
    policy = Policy(a.policy, originals)

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            reply = policy.reply(body["messages"])
            prompt_chars = sum(len(text_of(m["content"])) for m in body["messages"])
            out = json.dumps({"choices": [{"message": {"role": "assistant", "content": reply}}],
                              "usage": {"prompt_tokens": prompt_chars // 4, "completion_tokens": len(reply) // 4}})
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(out.encode())

        def log_message(self, *args):
            pass

    print(f"mock model ({a.policy}, {len(originals)} tasks) on http://127.0.0.1:{a.port}/v1", flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()


if __name__ == "__main__":
    main()
