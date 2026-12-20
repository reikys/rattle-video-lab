#!/usr/bin/env python3
"""Audit LEFT raw-stage pair records and render a focused candidate figure."""
import argparse, collections, csv, html, json, math, random, re, statistics as st
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--dev-1', type=Path)
p.add_argument('--dev-4', type=Path)
p.add_argument('--holdout', type=Path, action='append', default=[], help='Completed cove.jsonl file; repeat for both measured budgets')
a=p.parse_args()
fields=('fixture','cpu_count','lane','phase','rep','slot','ns','cpu_s','rss_kib','output_sha256')
files=ROOT/'evidence/raw-left'
runs=[]; reported=[]
if a.dev_1 or a.dev_4:
    assert a.dev_1 and a.dev_4, 'Supply both developer run directories when importing.'
    def add(path,fixture,budget=None):
        assert (path.parent/'complete').read_text().strip()=='complete'
        data=[json.loads(l) for l in path.read_text().splitlines()]
        report=data[-1]
        if budget is not None: assert len(report['cpus'])==budget
        budget=len(report['cpus'])
        runs.extend([{**x,'fixture':fixture,'cpu_count':budget} for x in data[:-1]])
        reported.append({'fixture':fixture,**report})
    for budget,d in ((1,a.dev_1),(4,a.dev_4)):
        for name in ('low','motion'):
            add(d/f'{name}.jsonl',name,budget)
    for file in a.holdout:
        add(file,'cove')
else:
    assert not a.holdout, 'When importing holdout data, specify both developer run directories.'
    with (files/'runs.csv').open() as f:
        runs=list(csv.DictReader(f))
    for row in runs:
        for k in ('cpu_count','rep','slot','ns','rss_kib'):
            row[k]=int(row[k])
        row['cpu_s']=float(row['cpu_s'])
    reported=json.loads((files/'source-summaries.json').read_text())
want={}
for x in reported:
    key=x['fixture'],len(x['cpus'])
    assert key not in want
    want[key]=x
labels={'cove':'La Jolla Cove · holdout','low':'Low motion · development','motion':'Higher motion · development'}
verification=[]
for fixture,budget in sorted(want,key=lambda x:(x[1],('cove','low','motion').index(x[0]))):
    report=want[fixture,budget]
    assert report['pairs']==24 and report['cpus']==([2] if budget==1 else [2,3,4,5])
    chosen=report['baseline']
    rows=[r for r in runs if r['fixture']==fixture and r['cpu_count']==budget]
    hashes={r['output_sha256'] for r in rows}
    assert len(hashes)==1 and re.fullmatch('[0-9a-f]{64}',next(iter(hashes)))
    assert all(r['ns']>0 and r['rss_kib']>0 and r['cpu_s']>=0 for r in rows)
    options=('F0','F1') if budget==1 else ('F0','F1','F2','F4')
    rng=random.Random(1220)
    pilot=collections.defaultdict(list)
    for i in range(3):
        order=list(options); rng.shuffle(order)
        p_rows=[r for r in rows if r['phase']=='pilot' and r['rep']==i]
        assert [r['lane'] for r in p_rows]==order
        for r in p_rows: pilot[r['lane']].append(r['ns'])
    assert chosen==min(options,key=lambda k:st.median(pilot[k]))
    starts=['R',chosen]*12; rng.shuffle(starts)
    groups={'R':[],chosen:[]}
    times={'R':[],chosen:[]}
    assert sum(r['phase']=='pair' for r in rows)==48
    for i,start in enumerate(starts):
        pair=[r for r in rows if r['phase']=='pair' and r['rep']==i]
        assert len(pair)==2 and [r['slot'] for r in pair]==[0,1] and pair[0]['lane']==start
        b={r['lane']:r for r in pair}
        assert set(b)==set(times)
        groups[start].append(b[chosen]['ns']/b['R']['ns'])
        for lane in times: times[lane].append(b[lane]['ns']/1e6)
    m=st.median(groups['R']+groups[chosen])
    boot=sorted(st.median([v for g in groups.values() for v in rng.choices(g,k=len(g))]) for _ in range(10000))
    ci=boot[250],boot[9749]
    assert m==report['paired_median_speed'] and list(ci)==report['paired_95pct']
    verification.append(dict(fixture=fixture,cpu_count=budget,logical_cpu_indices=report['cpus'],pairs=24,
        label=labels[fixture],baseline=chosen,speed=m,ci=list(ci),output_sha256=next(iter(hashes)),
        wall_ms_median_p95={k:[st.median(v), sorted(v)[22]] for k,v in times.items()}))
    print(f'{fixture}, {budget} logical CPU: 24 paired ratios, order, route, digest and bootstrap verified.')
assert len(verification) in (4,5,6)
if a.dev_1:
    with (files/'runs.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n')
        w.writeheader(); w.writerows(runs)
    (files/'source-summaries.json').write_text(json.dumps(reported,indent=2)+'\n')
(files/'summary.json').write_text(json.dumps(dict(device='AMD EPYC 7763',frames_per_run=24,
    ffmpeg_revision='74e4393595cf2b5857f0da925c4e0dd74ea306e5',candidate='official Rattle O3; application unproved',
    task='packed BT.709 limited LEFT I420 3840×2160 to packed LEFT I420 1920×1080; no codec',
    results=verification),indent=2)+'\n')
bounds=[v for r in verification for v in r['ci']]
axis_lo=min(.5,.5*math.floor(2*min(bounds)))
axis_hi=max(3,.5*math.ceil(2*max(bounds)))
x=lambda v: 24+(v-axis_lo)*412/(axis_hi-axis_lo)
ink,muted,teal,rule='#171717','#5E6462','#1F6F5F','#E4E7E5'
rows=len(verification); h=324+52*rows
desc=' '.join(f'{z["label"]}, {z["cpu_count"]} logical CPU budget: {z["speed"]:.2f} times, 95% interval {z["ci"][0]:.2f} to {z["ci"][1]:.2f}.' for z in verification)
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="460" height="{h}" viewBox="0 0 460 {h}" role="img" aria-labelledby="t d">',
 '<title id="t">Raw LEFT I420 box resize</title>',
 f'<desc id="d">{html.escape(desc)} Pinned FFmpeg 9.1 versus official Rattle O3 candidate, application unproved. Encoded media is not measured.</desc>',
 f'<rect width="460" height="{h}" fill="#fff"/>','<g font-family="Arial, Liberation Sans, sans-serif" style="font-variant-numeric:tabular-nums">']
def tx(px,py,s,size=15,c=ink,b=False,anc='start'):
    svg.append(f'<text x="{px:.1f}" y="{py}" font-size="{size}" fill="{c}" font-weight="{700 if b else 400}" text-anchor="{anc}">{html.escape(s)}</text>')
def line(px,py,x2,y2,c=rule,sw=1,dash='none'):
    svg.append(f'<line x1="{px:.2f}" y1="{py}" x2="{x2:.2f}" y2="{y2}" stroke="{c}" stroke-width="{sw}" stroke-dasharray="{dash}"/>')
tx(24,35,'Raw LEFT I420 · 4K → 1080p',24,ink,True)
tx(24,62,'Official Rattle O3 candidate · unproved',15,muted)
tx(24,93,'Paired FFmpeg ÷ Rattle wall time',18,ink,True)
tx(24,115,'Above 1× favors Rattle · 95% bootstrap intervals',15,muted)
y=149
for budget in (1,4):
    tx(24,y,f'{budget} logical CPU' + ('s' if budget==4 else '') + ' · AMD EPYC 7763',16,ink,True)
    line(24,y+10,436,y+10)
    y+=37
    for r in [r for r in verification if r['cpu_count']==budget]:
        m=r['speed']; l,u=r['ci']; hold=r['fixture']=='cove'
        c=teal if hold else muted
        tx(24,y,r['label'],15,ink,hold)
        tx(436,y,f'{m:.2f}× [{l:.2f}, {u:.2f}]',15,c,hold,'end')
        line(x(1),y+11,x(1),y+32,muted,1.2,'3 3')
        line(x(l),y+21,x(u),y+21,c,2)
        for v in (l,u): line(x(v),y+16,x(v),y+26,c,1.5)
        svg.append(f'<circle cx="{x(m):.2f}" cy="{y+21}" r="5" fill="{c}"/>')
        y+=52
    y+=6
line(24,y-13,436,y-13)
for i in range(round((axis_hi-axis_lo)*2)+1):
    v=axis_lo+i*.5
    line(x(v),y-13,x(v),y-8,muted)
    tx(x(v),y+9,f'{v:g}×',15,muted,False,'middle')
line(24,y+26,436,y+26)
tx(24,y+49,'24 pairs per fixture and budget · byte-identical',15,muted)
tx(24,y+71,'Pinned FFmpeg 9.1 · 24 raw frames/run · no codec',15,muted)
svg.extend(['</g>','</svg>'])
(ROOT/'assets/raw-left-box.svg').write_text('\n'.join(svg)+'\n')
table=['# Measured raw LEFT file-to-file rows','',
       '| Fixture | Logical CPU budget | FFmpeg median / p95 | Rattle median / p95 | Paired median (95% interval) |',
       '|:--|--:|--:|--:|--:|']
for r in verification:
    b,t=r['wall_ms_median_p95'][r['baseline']],r['wall_ms_median_p95']['R']
    l,u=r['ci']
    table.append(f'| {r["label"]} | {r["cpu_count"]} | {b[0]:.1f} / {b[1]:.1f} ms | {t[0]:.1f} / {t[1]:.1f} ms | {r["speed"]:.2f}× ({l:.2f}–{u:.2f}) |')
table+=['','All rows: 24 pairs and 24 frames per run, exact output digest, pinned FFmpeg 9.1. See [protocol and credits](BENCHMARK-RAW-LEFT.md).']
(ROOT/'RAW-LEFT-MEASURED.md').write_text('\n'.join(table)+'\n')
