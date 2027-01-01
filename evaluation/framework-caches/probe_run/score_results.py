#!/usr/bin/env python3
"""Scoring driver (declared in PLAN_ADDENDUM4.md). Reads probe outcomes, applies the documentation judgements
(DOC_READING below: default key stated?, inputs covered explicitly; the reasons per package are in the private bundle until v1.1),
scores E1-E8 for Stage A, Stage B and pooled. Package names are replaced by IDs in the public copy."""
import csv, collections, json, os
BASE=os.environ.get('FC_RESULTS','results')
O=BASE+'/probes/outcomes.csv'
stageA=None   # Stage A membership is released with the names in v1.1 (file stage_membership.csv, one 'eco:ID' per line); without it only the pooled cut is scored
if os.path.exists(BASE+'/stage_membership.csv'): stageA=set(l.strip() for l in open(BASE+'/stage_membership.csv') if l.strip())
HEADER_INPUTS={'cookie','x_tenant','accept','accept_language','accept_encoding','host','x_forwarded_proto'}
IDENT={'authorization','cookie','x_tenant'}
# (default key stated in docs?, inputs covered explicitly, reading note)
DOC_READING={
 'crates:P04':(True,IDENT,''),
 'crates:P13':(True,set(),''),
 'crates:P15':(True,set(),''),
 'npm:F01':(False,set(),''),
 'npm:F02':(False,set(),''),
 'npm:F03':(False,set(),''),
 'npm:P03':(True,set(),''),
 'npm:P05':(False,IDENT,''),
 'npm:P08':(False,HEADER_INPUTS,''),
 'npm:P10':(True,set(),''),
 'npm:P11':(True,set(),''),
 'npm:P12':(True,IDENT,''),
 'pypi:F04':(False,set(),''),
 'pypi:P01':(True,set(),''),
 'pypi:P02':(True,IDENT,''),
 'pypi:P06':(True,set(),''),
 'pypi:P07':(True,set(),''),
 'pypi:P09':(True,set(),''),
 'pypi:P14':(True,set(),''),
 'pypi:P16':(True,IDENT,''),
}
rows=list(csv.DictReader(open(O))); pk=collections.OrderedDict()
for r in rows: pk.setdefault(r['package'],{})[r['probe']]=r
probes=list(next(iter(pk.values())).keys())
def eco(p): return p.split(':')[0]
doc=[]
for p,d in pk.items():
    a,expl,note=DOC_READING[p]
    for x in probes:
        if d[x]['outcome']=='shared':
            status='documented' if (a or x in expl) else 'undocumented'
            doc.append({'package':p,'probe':x,'doc_status':status,'basis':('default key stated' if a else ('input covered explicitly' if x in expl else 'neither')),'note':note})
with open(BASE+'/doc_judgement_rerun.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(doc[0].keys())); w.writeheader(); w.writerows(doc)
def score(pkgs,label):
    P={p:pk[p] for p in pk if p in pkgs}
    n=len(P); e={}
    sh=lambda x:[p for p,d in P.items() if d[x]['outcome']=='shared']
    e['E1 (>=15 qualifying)']=(n>=15,f"{n} qualifying")
    e['E2 (>=3 share Authorization)']=(len(sh('authorization'))>=3,f"{len(sh('authorization'))} packages")
    e['E3 (>=3 share Cookie)']=(len(sh('cookie'))>=3,f"{len(sh('cookie'))} packages")
    pairs=[(p,x) for p in P for x in ('authorization','cookie') if P[p][x]['outcome']=='shared']
    und=[1 for (p,x) in pairs if next(d for d in doc if d['package']==p and d['probe']==x)['doc_status']=='undocumented']
    e['E4 (majority of Authorization/Cookie shared pairs undocumented)']=(len(pairs)>0 and len(und)*2>len(pairs),f"{len(und)} of {len(pairs)} pairs undocumented")
    e['E5 (>=1 ignores handler-set Vary)']=(len(sh('vary_honoured'))>=1,f"{len(sh('vary_honoured'))} packages")
    g=[p for p,d in P.items() if d['accept_encoding']['gzip_to_identity']=='True']
    e['E6 (>=1 serves gzip to identity caller)']=(len(g)>=1,f"{len(g)} packages")
    ecos=collections.Counter(eco(p) for p in P if any(P[p][x]['outcome']=='shared' for x in probes))
    e['E7 (>=1 shared outcome in each of 3 ecosystems)']=(all(ecos.get(k,0)>=1 for k in ('npm','pypi','crates')),str(dict(ecos)))
    pred=[p for p in ('npm:P05','pypi:P14') if p in P]
    if pred:
        miss=[p for p in pred if any(P[p][x]['outcome']!='shared' for x in ('authorization','cookie'))]
        e['E8 (a predicted package does not share Authorization/Cookie)']=(len(miss)>=1,f"tested {pred}; separated on: {miss}")
    else: e['E8']=(None,'not scorable')
    return e
res={}
cuts=[('Pooled A+B',set(pk))]
if stageA: cuts=[('Stage A',stageA),('Stage B',set(pk)-stageA)]+cuts
for label,pkgs in cuts:
    res[label]=score(pkgs,label)
    print("\n==",label)
    for k,(ok,info) in res[label].items(): print(f"  {k:66} {'HIT ' if ok else ('MISS' if ok is False else 'n/a ')}  {info}")
# per-input counts (pooled): shared / separate / not cached / error
print("\nPer-input outcome counts (pooled, 20 packages): shared / separate / not cached / error")
for x in probes:
    c=collections.Counter(pk[p][x]['outcome'] for p in pk)
    print(f"  {x:20} {c['shared']:>3} {c['separate']:>3} {c['not cached']:>3} {c['error']:>3}")
json.dump({k:{kk:[vv[0],vv[1]] for kk,vv in v.items()} for k,v in res.items()},open(BASE+'/expectations_scored_rerun.json','w'),indent=1)
sec=collections.defaultdict(list)
for d in doc:
    if d['probe'] in IDENT and d['doc_status']=='undocumented': sec[d['package']].append(d['probe'])
print("\nSecurity-type (shared on Authorization/Cookie/X-Tenant AND undocumented):")
for p,v in sec.items(): print("  ",p,v)
