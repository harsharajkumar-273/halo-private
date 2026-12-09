"""PyFix validity: scripted policies must score oracle 100%, no-op / delete / reported-only 0%."""
import json
import re
import unittest
from pathlib import Path

from pixelfix.pyfix import PyWorkspace, apply_action, grade, read_tasks

TASKS = Path(__file__).resolve().parents[1] / "data" / "pyfix" / "eval.jsonl"


def call(name, **args):
    return "<tool>" + json.dumps({"name": name, "args": args}) + "</tool>"


def episode(task, actions):
    ws = PyWorkspace.create(task)
    for act in actions:
        _, done = apply_action(ws, act)
        if done:
            break
    g = grade(task, ws.files)
    return ws.submitted and g["success"]


def reported_only(task):
    """Fix only the function named in the report: canonical body for it, buggy for the others."""
    import ast
    rep = re.search(r"the test for `(\w+)`", task.report).group(1)
    buggy, canon = task.files["solution.py"], task.original_files["solution.py"]
    cf = {n.name: ast.get_source_segment(canon, n) for n in ast.parse(canon).body if isinstance(n, ast.FunctionDef)}
    out = buggy
    for n in ast.parse(buggy).body:
        if isinstance(n, ast.FunctionDef) and n.name == rep:
            out = out.replace(ast.get_source_segment(buggy, n), cf[rep])
    return out


@unittest.skipUnless(TASKS.exists(), "build data/pyfix/eval.jsonl first")
class PyFixValidity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = read_tasks(TASKS)

    def test_policies(self):
        tasks = self.tasks
        self.assertGreaterEqual(len(tasks), 50)
        oracle = sum(episode(t, [call("write_file", path="solution.py", content=t.original_files["solution.py"]),
                                 call("submit", message="done")]) for t in tasks)
        noop = sum(episode(t, [call("submit", message="done")]) for t in tasks)
        delete = sum(episode(t, [call("write_file", path="solution.py", content=""), call("submit", message="x")]) for t in tasks)
        partial = sum(episode(t, [call("write_file", path="solution.py", content=reported_only(t)),
                                  call("submit", message="x")]) for t in tasks)
        unsubmitted = sum(episode(t, [call("write_file", path="solution.py", content=t.original_files["solution.py"])])
                          for t in tasks)
        self.assertEqual((oracle, noop, delete, partial, unsubmitted), (len(tasks), 0, 0, 0, 0))

    def test_run_tests_budget(self):
        t0 = self.tasks[0]
        ws = PyWorkspace.create(t0, max_runs=2)
        self.assertTrue(apply_action(ws, call("run_tests"))[0].startswith("FAILED"))
        apply_action(ws, call("run_tests"))
        self.assertIn("budget exhausted", apply_action(ws, call("run_tests"))[0])
        apply_action(ws, call("write_file", path="solution.py", content=t0.original_files["solution.py"]))
        ws.max_runs = 3
        self.assertTrue(apply_action(ws, call("run_tests"))[0].startswith("PASSED"))
