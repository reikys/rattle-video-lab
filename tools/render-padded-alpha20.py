#!/usr/bin/env python3
"""One evidence source for the inline figure and exact reproducibility tables."""
from pathlib import Path
import html
import json
import math
import statistics
import sys

run,out=map(Path,sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
data=json.loads((run/'summary.json').read_text())
rows=[json.loads(line) for line in (run/'runs.jsonl').read_text().splitlines()]
rep=[r for r in rows if type(r['block']) is int]
names=[('iss','ISS Earth'),('aurora','ISS Aurora'),('earthday','Earth Day'),('lucy','Lucy')]
labels=dict(names)
assert len(rows)==336 and len(rep)==288 and all(x['exact']==(144 if x['clip']=='lucy' else 192) for x in rows)
assert sum(x['exact'] for x in rep)==51840
assert len({(x['clip'],x['lane'],x['block']) for x in rows})==len(rows)
refs={'direct_pread41':'libswscale pread 4×1','direct_mmap41':'libswscale mmap 4×1',
      'direct_mmap22':'libswscale mmap 2×2','direct_mmap14':'libswscale mmap 1×4','ff42':'FFmpeg CLI 4+2'}
plot=[]
for k,_ in names:
    v=data[k]
    block={n:{x['block']:x['wall_s'] for x in rep if x['clip']==k and x['lane']==n} for n in (*refs,'rattle')}
    assert all(set(b)==set(range(12)) for b in block.values())
    for n in refs:
        derived=statistics.median(block[n][i]/block['rattle'][i] for i in range(12))
        assert abs(derived-v['refs'][n]['paired_speed'])<1e-12
    n=min(refs,key=lambda n:v['refs'][n]['paired_speed'])
    z=v['refs'][n]
    ratio=z['paired_speed']; lo,hi=z['ci95']
    assert 1<lo<=ratio<=hi and ratio>=1.2,'Release evidence rule not met'
    plot.append((k,n,ratio,lo,hi))
table=['| Clip | Strongest tested FFmpeg 9.1 | FFmpeg wall | Rattle wall | Paired speed (95% CI) | Rattle p95 | Processing rate |','| :--- | :--- | ---: | ---: | ---: | ---: | ---: |']
extra=['| Clip | Rattle CPU s | FFmpeg CPU s | Rattle p95 s | FFmpeg p95 s | Peak process RSS MiB (R / FF) | Wall SD s (R / FF) |','| :--- | ---: | ---: | ---: | ---: | ---: | ---: |']
for k,n,v,lo,hi in plot:
    a,b=data[k]['lanes']['rattle'],data[k]['lanes'][n]
    table.append(f"| {labels[k]} | {refs[n]} | {b['median_wall_s']:.3f} s | {a['median_wall_s']:.3f} s | {v:.2f}× [{lo:.2f}, {hi:.2f}] | {a['p95_s']:.3f} s | {a['fps']:.0f} frames/s |")
    extra.append(f"| {labels[k]} | {a['cpu_s']:.3f} | {b['cpu_s']:.3f} | {a['p95_s']:.3f} | {b['p95_s']:.3f} | {a['peak_rss_kib']/1024:.0f} / {b['peak_rss_kib']/1024:.0f} | {a['stddev_s']:.3f} / {b['stddev_s']:.3f} |")
(out/'table.md').write_text('\n'.join(table)+'\n\n'+'\n'.join(extra)+'\n')
ink,muted,accent='#171717','#5E6462','#1F6F5F'
left=1.
right=max(1.75,math.ceil(max(x[-1] for x in plot)*4)/4)
step=.25 if right-left<=1.5 else .5
right=math.ceil(right/step)*step
def xpos(r): return 144+(r-left)/(right-left)*336
s=['<svg xmlns="http://www.w3.org/2000/svg" width="600" height="439" viewBox="0 0 600 439" role="img" aria-labelledby="title desc">',
   '<title id="title">LEFT raw 4K to dual NV12, compared with FFmpeg 9.1</title>',
   '<desc id="desc">Four file-to-file comparisons against the strongest tested FFmpeg 9.1 path. Dots are paired medians; bars are percentile bootstrap 95% intervals.</desc>',
   '<rect width="600" height="439" fill="#FFFFFF"/>',
   f'<g fill="{ink}" font-family="Arial, Helvetica, sans-serif" font-variant-numeric="tabular-nums">']
def tx(x,y,t,sz=20,b=400,a='start',color=ink):
    s.append(f'<text x="{x:.2f}" y="{y}" font-size="{sz}" font-weight="{b}" text-anchor="{a}" fill="{color}">{html.escape(t)}</text>')
def line(x1,y1,x2,y2,color=muted,w=1,pattern=None):
    d=f' stroke-dasharray="{pattern}"' if pattern else ''
    s.append(f'<line x1="{x1:.2f}" y1="{y1}" x2="{x2:.2f}" y2="{y2}" stroke="{color}" stroke-width="{w}"{d}/>')
tx(25,38,'LEFT 4K to dual NV12',29,600)
tx(25,69,'File-to-file speed vs strongest tested FFmpeg 9.1',20,400,color=muted)
line(xpos(1),112,xpos(1),331,muted,1.5,'4 5')
tx(xpos(1),101,'Parity',20,400,'middle',muted)
for i,(k,n,v,lo,hi) in enumerate(plot):
    y=137+54*i
    tx(25,y+6,labels[k],20)
    line(xpos(lo),y,xpos(hi),y,accent,2)
    for a in (lo,hi):line(xpos(a),y-6,xpos(a),y+6,accent,2)
    s.append(f'<circle cx="{xpos(v):.2f}" cy="{y}" r="6" fill="{accent}"/>')
    tx(572,y+7,f'{v:.2f}×',21,600,'end')
line(144,331,480,331,muted,1.2)
for i in range(round((right-left)/step)+1):
    x=left+i*step
    line(xpos(x),331,xpos(x),338)
    tx(xpos(x),360,f'{x:.2f}×',20,400,'middle')
tx(25,397,'Paired median and 95% interval · 12 pairs per clip',20,400,color=muted)
tx(25,424,'4 logical CPUs · 72 or 96 frames per run · outputs synced',20,400,color=muted)
s.append('</g></svg>')
(out/'speed.svg').write_text('\n'.join(s)+'\n')
print([(k,n,round(v,5),lo,hi) for k,n,v,lo,hi in plot])
