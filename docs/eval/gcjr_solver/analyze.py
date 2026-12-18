"""Verify repeat, produce summary tables, paired analysis, and SVG budget plots."""
import csv
import gzip
import hashlib
import json
import math
import random
from collections import Counter, defaultdict
from run import CAPS, HERE, METHODS

def write(file,rows):
    with (HERE/file).open('w') as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

path = HERE/'run.jsonl.gz'
assert path.read_bytes()==(HERE/'repeat.jsonl.gz').read_bytes()
rows = [json.loads(l) for l in gzip.open(path)]
keys = {(r['question'],r['condition'],r['method'],r['cap']) for r in rows}
assert len(keys)==len(rows)==185*6*4*8
assert all(not r['complete'] or r['audit'] for r in rows)
(HERE/'reproducibility.txt').write_text(f'{len(keys)} unique rows in each fresh process. Compressed SHA-256 for both: {hashlib.sha256(path.read_bytes()).hexdigest()}\n')
groups = defaultdict(list)
for r in rows:
    for stratum in ['all',r['condition'],'common' if r['contained'] else 'outside']:
        groups[stratum,r['method'],r['cap']].append(r)
summary = []
for (stratum,m,cap),v in groups.items():
    row = dict(stratum=stratum,method=m,budget=cap,n=len(v))
    for k in ['exact','complete','audit','empty','incorrect_nonempty','unknown','queries']:
        row[k] = sum(r[k] or 0 for r in v)
    row.update(domain_recovered=sum(r['domain_exact'] is True for r in v) if m=='gcjr' else '',
               unsupported=sum(r['status']=='unsupported' for r in v),errors=sum(r['error'] is not None for r in v))
    summary.append(row)
write('summary.csv',summary)

indexed = {(r['question'],r['condition'],r['method']):r for r in rows if r['cap']==40}
qs = sorted({q for q,_,_ in indexed})
cs = sorted({c for _,c,_ in indexed})
def percentile(v,p):
    h=(len(v)-1)*p
    return v[int(h)]*(1-h%1)+v[math.ceil(h)]*(h%1)
contrasts = []
for m in METHODS[1:]:
    differences = []
    discord = Counter()
    for q in qs:
        a,b = [[indexed[q,c,k]['exact'] for c in cs] for k in [m,'gcjr']]
        differences.append((sum(a)-sum(b))/6)
        discord[all(a),all(b)] += 1
    rng=random.Random(185)
    boot=sorted(math.fsum(rng.choices(differences,k=len(qs)))/len(qs) for _ in range(10000))
    x,y=discord[True,False],discord[False,True]
    p=min(1,2*sum(math.comb(x+y,i) for i in range(min(x,y)+1))/2**(x+y))
    contrasts.append(dict(method=m,reference='gcjr',questions=len(qs),difference=math.fsum(differences)/len(qs),
                          ci_low=percentile(boot,.025),ci_high=percentile(boot,.975),
                          all_six_wins=x,all_six_losses=y,exact_p=p))
running=0
for j,r in enumerate(sorted(contrasts,key=lambda r:r['exact_p'])):
    running=max(running,min(1,r['exact_p']*(len(contrasts)-j)))
    r['holm_p']=running
write('contrasts.csv',contrasts)

# Aligned small multiples avoid hiding ties between methods.
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="860" height="570" viewBox="0 0 860 570"><rect width="100%" height="100%" fill="white"/><g font-family="sans-serif" fill="#222">']
svg+=['<text x="28" y="28" font-size="20">Recovery and certification across 1,110 conditions</text>',
      '<text x="28" y="52" fill="#145a91">Solid: unrestricted exact recovery</text>',
      '<text x="360" y="52" fill="#b14b18">Dashed: complete within method domain</text>']
for i,m in enumerate(METHODS):
    x,y=75+(i%2)*415,105+(i//2)*232
    svg.append(f'<text x="{x}" y="{y-16}" font-size="17">{m.upper()}</text>')
    for pct in [0,50,100]:
        h=y+140-1.4*pct
        svg.append(f'<path d="M{x} {h}h320" stroke="#ddd"/><text x="{x-5}" y="{h+4}" text-anchor="end" font-size="12">{pct}%</text>')
    for j,b in enumerate(CAPS):
        svg.append(f'<text x="{x+45*j}" y="{y+161}" text-anchor="middle">{b}</text>')
    for k,color,dash in [('exact','#145a91',''),('complete','#b14b18','6 4')]:
        coords=[]
        for j,b in enumerate(CAPS):
            g=groups['all',m,b]
            coords.append(f'{x+45*j},{y+140-140*sum(r[k] for r in g)/len(g):.2f}')
        svg.append(f'<polyline points="{" ".join(coords)}" fill="none" stroke="{color}" stroke-width="3" stroke-dasharray="{dash}"/>')
svg.append('<text x="320" y="553">Additional query budget (discrete caps)</text></g></svg>')
(HERE/'budget.svg').write_text('\n'.join(svg))
