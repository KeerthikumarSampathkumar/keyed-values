"""Tally of the 16 read batches (gateway and cache-library study). Run from results/. Prints every table used in RESULTS.md."""
import csv, glob, collections
rows = []
for f in sorted(glob.glob('read_batch*.csv')): rows += list(csv.DictReader(open(f)))
assert len({(r['owner'].lower(), r['repo'].lower()) for r in rows}) == len(rows) == 382
mech = {(r['owner'].lower(), r['repo'].lower()): r['dominant_language'] for r in csv.DictReader(open('lang_of_qualifying.csv'))}
cand = {(r['owner'].lower(), r['repo'].lower()): r['sources'] for r in csv.DictReader(open('candidates.csv'))}
def norm(l): return 'TypeScript/JS' if l in ('JavaScript', 'TypeScript', 'TypeScript/JS') else l
for r in rows:
    k = (r['owner'].lower(), r['repo'].lower())
    r['mech'] = mech[k]; r['read'] = norm(r['language'])
    r['src'] = 'list' if any(s.startswith('L') for s in cand[k].split(';')) else 'npm-only'
print('all read:', collections.Counter(r['class'] for r in rows))
q = [r for r in rows if r['class'] != 'no_model_cache']
print('qualifying:', len(q), collections.Counter(r['class'] for r in q))
for lab in ('mech', 'read'):
    print('by language, label =', lab)
    t = collections.defaultdict(collections.Counter)
    for r in q: t[r[lab]][r['class']] += 1
    for l, c in sorted(t.items(), key=lambda x: -sum(x[1].values())): print(' ', l, sum(c.values()), dict(c))
print('by source:')
for s in ('list', 'npm-only'):
    sub = [r for r in q if r['src'] == s]
    print(' ', s, 'read', sum(1 for r in rows if r['src'] == s), 'qualifying', len(sub), dict(collections.Counter(r['class'] for r in sub)))
seen = {'helicone/ai-gateway', 'helicone/helicone', 'kong/kong', 'langfuse/langfuse'}
q2 = [r for r in q if (r['owner'] + '/' + r['repo']).lower() not in seen]
print('without possibly-seen:', len(q2), dict(collections.Counter(r['class'] for r in q2)))
