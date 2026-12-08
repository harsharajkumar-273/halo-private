"""Build the PyFix task set from HumanEvalFix (bigcode/humanevalpack, python/test-00000-of-00001.parquet, MIT).

Usage: python scripts/build_pyfix.py PARQUET_OR_JSONL [--out data/pyfix/eval.jsonl] [--seed 0]

Problems are shuffled (seed) and grouped greedily into modules of three whose top-level names do not
collide. A group is kept only if: the canonical module passes every hidden test, the buggy module fails
every hidden test (so "three bugs" is true), and at least one function's example test fails on the buggy
module (that one becomes the reported failure).
"""
import argparse
import ast
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pixelfix.pyfix import FILE, run_python  # noqa: E402


def top_names(src):
    return {n.name for n in ast.parse(src).body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}


def module(rows, sol_key):
    imports = sorted({ln.strip() for r in rows for ln in (r["import"] or "").splitlines() if ln.strip()})
    head = "\n".join(imports)
    body = "\n\n".join(r["prompt"].strip("\n") + "\n" + r[sol_key].rstrip() for r in rows)
    return (head + "\n\n\n" if head else "") + body + "\n"


def test_prog(r, kind):
    return (r["test_setup"] or "") + "\n" + r[kind]


def build_group(rows):
    buggy, canon = module(rows, "buggy_solution"), module(rows, "canonical_solution")
    hidden = [test_prog(r, "test") for r in rows]
    if not all(run_python(canon + "\n\n" + t)[0] for t in hidden):
        return None, "canonical fails"
    if any(run_python(buggy + "\n\n" + t)[0] for t in hidden):
        return None, "a buggy function passes its hidden test"
    for r in rows:
        ok, out = run_python(buggy + "\n\n" + test_prog(r, "example_test"))
        if not ok:
            names = ", ".join(f"`{x['entry_point']}`" for x in rows)
            tail = "\n".join(out.strip().splitlines()[-6:])
            report = (f"Bug report: the test for `{r['entry_point']}` fails:\n{tail}\n\n"
                      f"solution.py defines {names}. The module has 3 bugs. Fix all of them; hidden tests check every "
                      f"function.")
            return {"problems": [x["task_id"] for x in rows], "entry_points": [x["entry_point"] for x in rows],
                    "files": {FILE: buggy}, "original_files": {FILE: canon}, "hidden_tests": hidden,
                    "visible_test": test_prog(r, "example_test"), "report": report}, None
    return None, "no example test fails"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("parquet")
    ap.add_argument("--out", default=str(ROOT / "data" / "pyfix" / "eval.jsonl"))
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    if a.parquet.endswith(".jsonl"):
        rows = [json.loads(l) for l in open(a.parquet) if l.strip()]
    else:
        import pandas as pd
        rows = pd.read_parquet(a.parquet).to_dict("records")
    random.Random(a.seed).shuffle(rows)
    groups, cur = [], []
    pool = list(rows)
    while pool:
        cur, names, rest = [], set(), []
        for r in pool:
            n = top_names(r["prompt"] + r["canonical_solution"])
            if len(cur) < 3 and not (n & names):
                cur.append(r)
                names |= n
            else:
                rest.append(r)
        if len(cur) == 3:
            groups.append(cur)
        pool = rest if len(cur) == 3 else []
    with ThreadPoolExecutor(8) as ex:
        results = list(ex.map(build_group, groups))
    out, drops = [], {}
    for i, (g, why) in enumerate(results):
        if g is None:
            drops[why] = drops.get(why, 0) + 1
            continue
        tid = f"pyfix_{i:03d}"
        out.append({"task_id": tid, "template_id": tid, **g})
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("".join(json.dumps(t) + "\n" for t in out))
    print(f"groups={len(groups)} kept={len(out)} dropped={drops} -> {a.out}")


if __name__ == "__main__":
    main()
