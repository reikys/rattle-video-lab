#!/usr/bin/env python3
"""Render the independently verified alpha.5 packaged replay only."""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
rows=[json.loads(x) for x in (root/'evidence/raw-left/packaged-cove-summary.jsonl').read_text().splitlines()]
assert [len(x['result']['cpus']) for x in rows]==[1,4] and all(x['result']['pairs']==24 for x in rows)
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="360" viewBox="0 0 800 360" role="img" aria-labelledby="t d">',
     '<title id="t">Linux alpha.5 packaged raw LEFT benchmark</title>',
     '<desc id="d">On independent La Jolla Cove, paired median 2.17 times on one logical CPU and 1.34 times with a four-CPU budget; exact I420 bytes.</desc>',
     '<rect x="0" y="0" width="800" height="360" rx="12" fill="#12232d"/>']
def txt(x,y,t,n=20,color="#f3f9fc",anchor="start"):
    svg.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{n}" fill="{color}" text-anchor="{anchor}">{t}</text>')
def line(x1,y1,x2,y2,color="#425c68",sw=2):
    svg.append(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{color}" stroke-width="{sw}" fill="none"/>')
def x(v):return 250+(v-.7)*173
txt(32,40,'RATTLE VIDEO LAB / ALPHA.5 PACKAGE',19,'#86ead0')
txt(32,83,'Raw LEFT 4K → 1080p',40)
txt(32,111,'La Jolla Cove · exact output · tuned FFmpeg 9.1 comparison',19,'#a9bfca')
line(x(1),133,x(1),275,'#d3dce0',1)
for record,y in zip(rows,(170,240)):
    q=record['result'];n=len(q['cpus']);v=q['paired_median_speed'];lo,hi=q['paired_95pct']
    txt(32,y-5,f'{n} logical CPU'+('s' if n>1 else ''),21)
    txt(32,y+25,f'{v:.2f}×  [{lo:.2f}, {hi:.2f}]',20,'#86ead0')
    line(x(lo),y,x(hi),y,'#86ead0',5)
    line(x(lo),y-8,x(lo),y+8,'#86ead0',2)
    line(x(hi),y-8,x(hi),y+8,'#86ead0',2)
    svg.append(f'<circle cx="{x(v)}" cy="{y}" r="9" fill="#86ead0" stroke="#12232d" stroke-width="2"/>')
line(x(.7),275,x(2.8),275)
for v in (1,1.5,2,2.5):
    line(x(v),275,x(v),281)
    txt(x(v),302,f'{v:g}×',17,'#a9bfca','middle')
txt(32,337,'24 matched pairs per budget · 95% intervals · no decoding or encoding',18,'#a9bfca')
svg.append('</svg>')
(root/'assets/raw-left-packaged.svg').write_text('\n'.join(svg)+'\n')
