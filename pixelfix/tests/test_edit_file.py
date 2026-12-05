"""edit_file (eval-only patch interface): exact unique search/replace, advertised only in patch mode.
    .venv/bin/python -m unittest tests.test_edit_file -v
"""
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pixelfix.protocol import apply_action, system_prompt  # noqa: E402
from pixelfix.tasks import read_jsonl  # noqa: E402
from pixelfix.workspace import Workspace  # noqa: E402


def _ws():
    task = read_jsonl(str(ROOT / "data/bench/eval.jsonl"))[0]
    ws = Workspace.create(task, None, allow_render=False)
    return ws


class EditFile(unittest.TestCase):
    def tearDown(self):
        os.environ.pop("PIXELFIX_EDIT_MODE", None)

    def test_prompt_switches_tool(self):
        ws = _ws()
        self.assertIn("write_file", system_prompt(ws))
        self.assertNotIn("edit_file", system_prompt(ws))
        os.environ["PIXELFIX_EDIT_MODE"] = "patch"
        p = system_prompt(ws)
        self.assertIn("edit_file", p)
        self.assertNotIn("(replaces the whole file)", p)

    def test_edit_unique_and_errors(self):
        ws = _ws()
        css = ws.files["styles.css"]
        line = next(l for l in css.splitlines() if l.strip() and css.count(l) == 1)
        call = {"name": "edit_file", "args": {"path": "styles.css", "old": line, "new": "/*x*/"}}
        obs, done = apply_action(ws, f"<tool>{json.dumps(call)}</tool>")
        self.assertTrue(obs.startswith("Edited styles.css"), obs)
        self.assertFalse(done)
        self.assertIn("/*x*/", ws.files["styles.css"])
        obs, _ = apply_action(ws, '<tool>{"name": "edit_file", "args": {"path": "styles.css", "old": "@@nope@@", "new": ""}}</tool>')
        self.assertIn("found 0 times", obs)
        obs, _ = apply_action(ws, '<tool>{"name": "edit_file", "args": {"path": "x.js", "old": "a", "new": "b"}}</tool>')
        self.assertTrue(obs.startswith("Error"))


if __name__ == "__main__":
    unittest.main()
