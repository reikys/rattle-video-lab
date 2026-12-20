from pathlib import Path
import json,random,statistics as st,sys
p=Path(sys.argv[1]); assert (p/'COMPLETE').is_file()
rows=[json.loads(s) for s in (p/'runs.jsonl').read_text().splitlines()]
rng=random.Random(220012)
def quant(xs,p):
    ys=sorted(xs);k=(len(xs)-1)*p;i=int(k)
    return ys[i]+(ys[min(i+1,len(ys)-1)]-ys[i])*(k-i)
summary={}
for budget in sorted({r['cpus'] for r in rows},key=lambda s:(len(s.split(',')),s)):
    points={}
    for r in rows:
        if r['phase']!='paired' or r['cpus']!=budget:continue
        side='Rattle' if r['lane']=='R' else 'FFmpeg'
        lane=points.setdefault(r['block'],{})
        assert side not in lane
        lane[side]=r
    assert len(points)==10 and sum(p['Rattle']['slot']==0 for p in points.values())==5
    assert len({r['lane'][0]*16+r['lane'][1] for b in points.values() for r in [b['FFmpeg']]})==1
    assert len({tuple(r['sha256']) for b in points.values() for r in b.values()})==1
    ratios=[b['FFmpeg']['ns']/b['Rattle']['ns'] for b in points.values()]
    boot=[st.median(rng.choices(ratios,k=len(ratios))) for _ in range(12000)]
    ref=next(iter(points.values()))['FFmpeg']['lane']
    z={'pairs':len(points),'paired_median_ratio':st.median(ratios),'paired_ci95':[quant(boot,.025),quant(boot,.975)],'reference':ref}
    for lane in ('Rattle','FFmpeg'):
        v=[b[lane] for b in points.values()]
        ms=[r['ns']/1e6 for r in v]
        z[lane]={'wall_median_ms':st.median(ms),'wall_p95_ms':quant(ms,.95),'wall_variance_ms2':st.variance(ms),
                 'cpu_median_s':st.median(r['cpu_s'] for r in v),'rss_median_kib':st.median(r['rss_kib'] for r in v)}
    summary[budget]=z
print(json.dumps(summary,indent=2))
