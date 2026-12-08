import json, sys, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from independent_grader import grade
def prof(r): return dict(goal=r['goal'], bmiRange=r['bmi'], diabetesStatus=r['dm'], delivery=r['delivery'], comorbidities=r['comorbidities'].split('+'))
def res(r, compat):
    g = grade(prof(r), compat=compat); ranked = r['app_ranked'].split('|') if r['app_ranked'] else []
    top = ranked[0] if ranked else None; fb = r['app_fallback'] in (True, 'True')
    if g['edge']: return 'edge_flagged' if fb else 'edge_confident_pick'
    if fb: return 'mismatch'
    if top in g['primary']: return 'exact'
    if top in g['acceptable']: return 'acceptable'
    return 'mismatch'
def summary(label):
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results', f'{label}.json'))); out = {}
    for mode in ('strict', 'compat'):
        for name in ('uniform100', 'fresh50'):
            c = collections.Counter(res(r, mode == 'compat') for r in d[name]); n = len(d[name])
            out[(mode, name)] = c
            print(f"{label:8} {mode:6} {name:10} exact {c['exact']/n:5.0%}  evidence-consistent {(c['exact']+c['acceptable'])/n:5.0%}  mismatch {c['mismatch']:2}  edge-flagged {c['edge_flagged']:2}  edge-confident-pick {c['edge_confident_pick']:2}")
    rows = d['perdrug']
    rec = {t: sum(res(r, False) == 'exact' for r in rows if r['target'] == t) / 50 for t in dict.fromkeys(r['target'] for r in rows)}
    ec = {t: sum(res(r, False) in ('exact','acceptable') for r in rows if r['target'] == t) / 50 for t in rec}
    print(f"{label:8} per-drug recall (strict): " + ", ".join(f"{t} {v:.0%}" for t, v in rec.items()))
    print(f"{label:8} per-drug evidence-consistent: " + ", ".join(f"{t} {v:.0%}" for t, v in ec.items()))
    return out, rec, ec
if __name__ == '__main__':
    for label in sys.argv[1:]: summary(label); print()
