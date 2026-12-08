"""PyFix validity: scripted policies must score oracle 100%, no-op / delete / reported-only 0%."""
import json
import re
from pathlib import Path

import pytest

from pixelfix.pyfix import PyWorkspace, apply_action, grade, read_tasks

TASKS = Path(__file__).resolve().parents[1] / "data" / "pyfix" / "eval.jsonl"
pytestmark = pytest.mark.skipif(not TASKS.exists(), reason="build data/pyfix/eval.jsonl first")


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


@pytest.fixture(scope="module")
def tasks():
    return read_tasks(TASKS)


def test_policies(tasks):
    assert len(tasks) >= 50
    oracle = sum(episode(t, [call("write_file", path="solution.py", content=t.original_files["solution.py"]),
                             call("submit", message="done")]) for t in tasks)
    noop = sum(episode(t, [call("submit", message="done")]) for t in tasks)
    delete = sum(episode(t, [call("write_file", path="solution.py", content=""), call("submit", message="x")]) for t in tasks)
    partial = sum(episode(t, [call("write_file", path="solution.py", content=reported_only(t)),
                              call("submit", message="x")]) for t in tasks)
    unsubmitted = sum(episode(t, [call("write_file", path="solution.py", content=t.original_files["solution.py"])])
                      for t in tasks)
    assert (oracle, noop, delete, partial, unsubmitted) == (len(tasks), 0, 0, 0, 0)


def test_run_tests_budget(tasks):
    ws = PyWorkspace.create(tasks[0], max_runs=2)
    assert apply_action(ws, call("run_tests"))[0].startswith("FAILED")
    apply_action(ws, call("run_tests"))
    assert "budget exhausted" in apply_action(ws, call("run_tests"))[0]
    apply_action(ws, call("write_file", path="solution.py", content=tasks[0].original_files["solution.py"]))
    ws.max_runs = 3
    assert apply_action(ws, call("run_tests"))[0].startswith("PASSED")
