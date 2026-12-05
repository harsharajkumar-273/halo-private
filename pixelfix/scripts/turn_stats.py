"""Usage: python scripts/turn_stats.py name=EVAL_DIR ... (each EVAL_DIR holds <set>/records.jsonl).
Per run x set: success, completion tokens/episode, turns/episode, turn outcome mix (valid call / empty / malformed)."""
import json, re, sys
R={}
R.update(dict(a.split('=',1) for a in sys.argv[1:]))
def kind(t):
  a=t['action'].strip(); o=t['observation']
  if not a: return 'empty'
  if o.startswith('No valid tool call') or o.startswith('Error: could not parse'): return 'malformed'
  return 'valid'
out={}
print(f"{'run':16}{'set':10}{'n':>4}{'succ':>7}{'tok/ep':>8}{'tok/succ':>9}{'turns':>6}{'valid':>7}{'empty':>7}{'malf':>7}")
for n,d in R.items():
  for s in ('big','realworld','single'):
    try: recs=[json.loads(l) for l in open(f'{d}/{s}/records.jsonl')]
    except FileNotFoundError: continue
    T=[kind(t) for r in recs for t in r['transcript']]; N=len(T)
    tok=sum(r['usage']['completion_tokens'] for r in recs)/len(recs)
    sc=sum(r['heldout_success'] for r in recs)
    row=dict(n=len(recs),success=sc/len(recs),tok_ep=tok,tok_per_success=sum(r['usage']['completion_tokens'] for r in recs)/max(1,sc),
      turns=N/len(recs),valid=T.count('valid')/N,empty=T.count('empty')/N,malformed=T.count('malformed')/N)
    out[f'{n}/{s}']=row
    print(f"{n:16}{s:10}{row['n']:4}{row['success']:7.3f}{tok:8.0f}{row['tok_per_success']:9.0f}{row['turns']:6.2f}{row['valid']:7.3f}{row['empty']:7.3f}{row['malformed']:7.3f}")

