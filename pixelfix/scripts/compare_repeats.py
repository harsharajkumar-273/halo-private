"""Compare two configurations, each evaluated in several independent runs (repeats of the same eval).

    python scripts/compare_repeats.py A=DIR1,DIR2,DIR3 B=DIR4,DIR5,DIR6 [--sets big,realworld,single]

Each DIR holds <set>/records.jsonl. For each set it reports, per configuration, the success rate of every run and
their mean and spread, then the difference B - A two ways:
  - per-task mean over runs, bootstrapped over templates (resample templates; within each, tasks keep their
    run-averaged outcome), so the interval reflects both template sampling and averaged-out run noise;
  - a hierarchical bootstrap that also resamples runs within each configuration, which keeps run-to-run noise in the
    interval instead of averaging it away.
"""
import json
import random
import statistics
import sys


def load(d, s):
    return {json.loads(l)["task_id"]: json.loads(l) for l in open(f"{d}/{s}/records.jsonl")}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sets = "big,realworld,single"
    for a in sys.argv[1:]:
        if a.startswith("--sets="):
            sets = a.split("=", 1)[1]
    cfg = {k: v.split(",") for k, v in (a.split("=", 1) for a in args)}
    (na, da), (nb, db) = list(cfg.items())[:2]
    for s in sets.split(","):
        A = [load(d, s) for d in da]
        B = [load(d, s) for d in db]
        tasks = sorted(set.intersection(*(set(r) for r in A + B)))
        temp = {t: A[0][t]["template_id"] for t in tasks}
        rate = lambda R: sum(bool(R[t]["heldout_success"]) for t in tasks) / len(tasks)
        ra, rb = [rate(R) for R in A], [rate(R) for R in B]
        print(f"\n=== {s} (n={len(tasks)} tasks, {len(set(temp.values()))} templates)")
        for n, rs in ((na, ra), (nb, rb)):
            sd = statistics.stdev(rs) if len(rs) > 1 else 0.0
            print(f"  {n:10s} runs " + " ".join(f"{x:.3f}" for x in rs) + f" | mean {statistics.mean(rs):.3f} sd {sd:.3f}")
        # outcome matrix per task: list of 0/1 per run
        oa = {t: [float(bool(R[t]["heldout_success"])) for R in A] for t in tasks}
        ob = {t: [float(bool(R[t]["heldout_success"])) for R in B] for t in tasks}
        by = {}
        for t in tasks:
            by.setdefault(temp[t], []).append(t)
        temps = list(by)
        rng = random.Random(0)
        n = 4000
        avg_d = statistics.mean(statistics.mean(ob[t]) - statistics.mean(oa[t]) for t in tasks)
        st1, st2 = [], []
        for _ in range(n):
            pick = [t for tp in (rng.choice(temps) for _ in temps) for t in by[tp]]
            st1.append(statistics.mean(statistics.mean(ob[t]) - statistics.mean(oa[t]) for t in pick))
            ia = [rng.randrange(len(da)) for _ in da]
            ib = [rng.randrange(len(db)) for _ in db]
            st2.append(statistics.mean(statistics.mean(ob[t][i] for i in ib) - statistics.mean(oa[t][i] for i in ia)
                                       for t in pick))
        q = lambda v: (sorted(v)[int(.025 * n)], sorted(v)[int(.975 * n)])
        lo1, hi1 = q(st1)
        lo2, hi2 = q(st2)
        print(f"  {nb}-{na}  {avg_d:+.3f}  templates-only CI [{lo1:+.3f},{hi1:+.3f}]  templates+runs CI [{lo2:+.3f},{hi2:+.3f}]")


if __name__ == "__main__":
    main()
