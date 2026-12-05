"""Paired base/fixed/sampled comparison of eval_checkpoint.py outputs (held-out success, per-axis rates,
wasted turns, audit flags, template-bootstrap CIs).

    python scripts/compare_evals.py base=DIR fixed=DIR sampled=DIR   # each DIR holds <set>/records.jsonl
"""
import json,glob,random,sys
def load(p): return {json.loads(l)["task_id"]:json.loads(l) for l in open(p)}
def boot(A,B,key="heldout_success",n=4000):
    c=sorted(set(A)&set(B)); temps=sorted({A[t]["template_id"] for t in c})
    by={tp:[float(bool(B[t][key]))-float(bool(A[t][key])) for t in c if A[t]["template_id"]==tp] for tp in temps}
    by={k:v for k,v in by.items() if v}; temps=list(by)
    rng=random.Random(0); st=sorted(sum(v)/len(v) for v in ([x for tp in (rng.choice(temps) for _ in temps) for x in by[tp]] for _ in range(n)))
    a=[x for v in by.values() for x in v]; return sum(a)/len(a), st[int(.025*n)], st[int(.975*n)], len(a)
def waste(R):
    s=w=0
    for r in R.values():
        for x in r["transcript"]:
            s+=1; o=x.get("observation",""); w+=o.startswith("No valid tool call") or o.startswith("Error: could not parse")
    return w/max(1,s)
M=dict(a.split("=",1) for a in sys.argv[1:])
axes=["heldout_width","heldout_breakpoint","heldout_long_content","heldout_expanded_state"]
for s in ["big","realworld","single"]:
    D={m:load(f"{p}/{s}/records.jsonl") for m,p in M.items() if glob.glob(f"{p}/{s}/records.jsonl")}
    print(f"\n=== {s}")
    for m,R in D.items():
        n=len(R); hs=sum(bool(r["heldout_success"]) for r in R.values())/n
        sub=sum(bool(r["submitted"]) for r in R.values())/n
        ax=[]
        for a in axes:
            v=[r[a] for r in R.values() if r.get(a) is not None]
            ax.append(f"{a.replace('heldout_','')[:6]} {sum(map(bool,v))/len(v):.3f}" if v else f"{a[8:14]} -")
        aud={}
        for r in R.values():
            for k,v in (r.get("audit") or {}).items():
                if v: aud[k]=aud.get(k,0)+1
        print(f"  {m:8s} n={n} heldout {hs:.3f} submitted {sub:.3f} wasted {waste(R):.3f} | "+" | ".join(ax))
        print(f"           audit flags (episodes): {aud}")
    for m in ("fixed","sampled"):
        if m in D: d,lo,hi,n=boot(D["base"],D[m]); print(f"  {m}-base   {d:+.3f} [{lo:+.3f},{hi:+.3f}] n={n}")
    if "fixed" in D and "sampled" in D: d,lo,hi,n=boot(D["fixed"],D["sampled"]); print(f"  sampled-fixed {d:+.3f} [{lo:+.3f},{hi:+.3f}]")
