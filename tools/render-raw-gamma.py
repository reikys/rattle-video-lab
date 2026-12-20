"""Verify recorded observations and render a portable 460 px inline SVG."""
from pathlib import Path
from statistics import median
from random import Random
from math import ceil
from html import escape
import csv,json
root=Path(__file__).resolve().parents[1]
rows=[]
for slug,name in [('sintel','Sintel trailer'),('flower','MDN Flower')]:
    d=root/'evidence'/slug
    s=json.loads((d/'summary.json').read_text())
    n=s['pairs']
    ff,r=s['ffmpeg_route'],'rattle-o3-fused'
    obs={}
    with (d/'runs.csv').open() as f:
        for row in csv.DictReader(f):
            if not row['pair'].isdigit(): continue
            assert row['output_hash']==s['output_hash']
            pair=obs.setdefault(int(row['pair']),{})
            assert row['lane'] not in pair
            pair[row['lane']]=float(row['wall_s'])
    assert len(obs)==n and sorted(obs)==list(range(1,n+1))
    assert all(set(o)=={ff,r} for o in obs.values())
    for name_lane in (ff,r):
        wall=sorted(o[name_lane] for o in obs.values())
        assert median(wall)==s['stats'][name_lane]['wall_median_s']
        assert wall[ceil(.95*n)-1]==s['stats'][name_lane]['p95_s']
    ratios=[obs[i][ff]/obs[i][r] for i in range(1,n+1)]
    rng=Random(122038)
    boot=sorted(median(rng.choices(ratios,k=n)) for _ in range(20000))
    assert [median(ratios),boot[500],boot[19500]]==s['paired_ffmpeg_over_rattle']
    rows.append((name,s,*s['paired_ffmpeg_over_rattle']))
assert len({s['cpu'] for _,s,*_ in rows})==1
C,S,T,L='#171717','#5E6462','#1F6F5F','#E4E7E5'
w,h=460,388
desc=' '.join(f'{n}: {m:.2f} times (95% paired bootstrap interval {l:.2f} to {u:.2f}); {s["pairs"]} pairs.' for n,s,m,l,u in rows)
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc">',
     '<title id="title">Raw luma gamma plus NV12 layout benchmark</title>',
     f'<desc id="desc">{escape(desc)} Same one CPU; codec decoding and encoding excluded.</desc>',
     f'<rect width="{w}" height="{h}" fill="#ffffff"/>','<g font-family="Arial, Liberation Sans, sans-serif" style="font-variant-numeric:tabular-nums">']
def text(x,y,label,size=15,color=C,bold=False,anchor='start'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(label)}</text>')
def line(x,y,x2,y2,c=L,stroke=1,dash='none'):
    svg.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{stroke}" stroke-dasharray="{dash}"/>')
text(24,35,'Raw gamma + NV12: 2.10–2.28×',25,C,True)
text(24,62,'Official-toolchain Rattle O3 candidate · unproved',15,S)
text(24,99,'Paired FFmpeg ÷ Rattle wall time',18,C,True)
text(24,121,'Above 1× favors Rattle · 95% bootstrap intervals',15,S)
x=lambda ratio:round(24+(ratio-.5)/2.5*412,3)
for y,(name,s,m,l,u) in zip((151,224),rows):
    assert .5<=l<=m<=u<=3
    text(24,y,name,17,C,True)
    text(24,y+22,f'{s["width"]}×{s["height"]} · {s["pairs"]} pairs',15,S)
    text(436,y+22,f'{m:.2f}× [{l:.2f}, {u:.2f}]',16,T,True,'end')
    line(x(1),y+30,x(1),y+49,S,1.2,'3 3')
    line(x(l),y+39,x(u),y+39,T,2)
    for v in (l,u): line(x(v),y+34,x(v),y+44,T,1.5)
    svg.append(f'<circle cx="{x(m)}" cy="{y+39}" r="5" fill="{T}"/>')
line(24,278,436,278)
for v in (.5,1,1.5,2,2.5,3):
    line(x(v),278,x(v),284,S)
    text(x(v),303,f'{v:g}×',15,S,anchor='middle')
line(24,320,436,320)
text(24,344,'120 frames per run · one CPU · byte-identical',15,S)
text(24,366,'Pinned FFmpeg 9.1 · raw file-to-file, no codec',15,S)
svg.extend(['</g>','</svg>'])
(root/'assets'/'raw-gamma-nv12.svg').write_text('\n'.join(svg)+'\n')
for n,s,m,l,u in rows: print(f'{n}: {s["pairs"]} pairs, matching hashes, median/p95 and 20k bootstrap verified.')
