"""PyFix: a second environment for the turn-budget study (paper section 5.5).

A task is a module, solution.py, holding three HumanEvalFix functions (bigcode/humanevalpack, MIT), each
with its human-written bug. The report shows one failing test and says the module has three bugs. Tools
mirror PixelFix: read_file, write_file, run_tests (runs only the reported test, budgeted like render),
submit. Success = submitted AND the full hidden test of every function passes; unsubmitted scores 0.

Model-written code runs in a subprocess (`python -I`, temp dir, CPU/file-size limits, wall timeout).
"""

from __future__ import annotations

import json
import os
import resource
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field

from .protocol import parse_tool_call

FILE = "solution.py"

SYSTEM_PROMPT = """You are a Python engineer fixing bugs in a small module.
File: solution.py. The bug report shows one failing test, but other functions may be broken too.
Your fix is graded by hidden tests that cover every function in the module.

Call exactly one tool per turn:
<tool>{"name": "<tool>", "args": {...}}</tool>

Tools:
- read_file: {"path": "solution.py"}
- write_file: {"path": "solution.py", "content": str}  (replaces the whole file)
- run_tests: {}  (runs the test from the bug report)
- submit: {"message": str}  (ends the episode)
run_tests can be called at most {budget} times.
"""


@dataclass
class PyTask:
    task_id: str
    template_id: str
    problems: list  # source task ids
    entry_points: list
    files: dict  # buggy module
    original_files: dict  # canonical module
    hidden_tests: list  # one test program (setup + check) per function
    visible_test: str
    report: str


def task_from_json(d: dict) -> PyTask:
    return PyTask(**d)


def read_tasks(path) -> list[PyTask]:
    return [task_from_json(json.loads(l)) for l in open(path) if l.strip()]


def _limits():
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 20, 1 << 20))
    os.setsid()


def run_python(source: str, timeout: float = 15.0) -> tuple[bool, str]:
    """Run a program in a fresh temp dir; returns (exit code 0, tail of stdout+stderr)."""
    with tempfile.TemporaryDirectory(prefix="pyfix_") as d:
        p = os.path.join(d, "prog.py")
        with open(p, "w") as f:
            f.write(source)
        try:
            r = subprocess.run([sys.executable, "-I", p], cwd=d, capture_output=True, text=True, timeout=timeout,
                               preexec_fn=_limits, env={"PATH": "/usr/bin:/bin", "PYTHONHASHSEED": "0"})
        except subprocess.TimeoutExpired:
            return False, f"Timed out after {timeout:.0f}s."
        out = (r.stdout + r.stderr).replace(d + "/", "")
        return r.returncode == 0, out[-1500:]


def grade(task: PyTask, files: dict) -> dict:
    src = files.get(FILE, "")
    per = [run_python(src + "\n\n" + t)[0] for t in task.hidden_tests]
    return {"success": all(per), "per_function": per, "n_pass": sum(per)}


@dataclass
class PyWorkspace:
    task: PyTask
    max_runs: int = 8
    files: dict = field(default_factory=dict)
    runs_used: int = 0
    submitted: bool = False

    @classmethod
    def create(cls, task: PyTask, max_runs: int = 8) -> "PyWorkspace":
        return cls(task=task, max_runs=max_runs, files=dict(task.files))

    def run_tests(self) -> str:
        if self.runs_used >= self.max_runs:
            return f"run_tests budget exhausted ({self.max_runs} calls)."
        self.runs_used += 1
        ok, out = run_python(self.files.get(FILE, "") + "\n\n" + self.task.visible_test)
        left = self.max_runs - self.runs_used
        return ("PASSED" if ok else "FAILED\n" + out) + f"\n({left} run_tests calls left)"


def system_prompt(ws: PyWorkspace) -> str:
    return SYSTEM_PROMPT.replace("{budget}", str(ws.max_runs))


def task_prompt(ws: PyWorkspace) -> str:
    return f"{ws.task.report}\n\nsolution.py:\n{ws.files[FILE]}"


def apply_action(ws: PyWorkspace, text: str) -> tuple[str, bool]:
    call = parse_tool_call(text)
    if call is None:
        return 'No valid tool call found. Use <tool>{"name": ..., "args": {...}}</tool>.', False
    name, args = call
    try:
        if name == "list_files":
            return FILE, False
        if name == "read_file":
            p = str(args["path"])
            return (ws.files[FILE] if p == FILE else f"Error: no file {p!r}."), False
        if name == "write_file":
            p = str(args["path"])
            if p != FILE:
                return f"Error: only {FILE} can be written.", False
            ws.files[FILE] = str(args["content"])
            return f"Wrote {FILE} ({len(ws.files[FILE])} chars).", False
        if name == "run_tests":
            return ws.run_tests(), False
        if name == "submit":
            ws.submitted = True
            return "Submitted.", True
    except (KeyError, ValueError, TypeError) as e:
        return f"Error: bad arguments for {name}: {e}", False
    return f"Error: unknown tool {name!r}.", False
