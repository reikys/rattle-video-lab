"""Generate the README benchmark SVG from the stored grouped benchmark summary."""
import argparse
import json
from pathlib import Path
from xml.sax.saxutils import escape

p=argparse.ArgumentParser()
p.add_argument('summary', type=Path)
p.add_argument('output', type=Path)
a=p.parse_args()
d=json.loads(a.summary.read_text())
assert d['control'] == 'group42' and d['n'] == 12
canvas=(720,440)
primary='#1F6F5F'
gray='#969D99'
ink='#171717'
muted='#505856'
origin,span=33,638
s=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {canvas[0]} {canvas[1]}" role="img" aria-labelledby="title desc">']
s += ['<title id="title">The public Rattle alpha.15 archive cut grouped 4K preview time</title>',
      '<desc id="desc">Median seconds, zero-based bars, 12 matched blocks: Rattle alpha.15 6.62, FFmpeg 9.1 4/2 8.22, FFmpeg 9.1 3/1 8.36. Paired speedup against the faster grouped baseline is 1.23×, 95% interval 1.20–1.26×.</desc>',
      '<rect width="720" height="440" fill="#FFFFFF"/>',
      '<g font-family="Arial, Helvetica, sans-serif" style="font-variant-numeric:tabular-nums">']
def text(x,y,value,sz=24,color=ink,weight=400,anchor='start'):
    s.append(f'<text x="{x}" y="{y}" font-size="{sz}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(value)}</text>')
text(33,48,'Faster concurrent 4K previews',35,ink,600)
text(33,86,'Actual alpha.15 download · same cache and CPU budget',24,muted)
for i,(k,name,c) in enumerate([('package','Rattle alpha.15',primary),('group42','FFmpeg 9.1 grouped · 4 / 2 threads',gray),('group31','FFmpeg 9.1 grouped · 3 / 1 threads',gray)]):
    v=d['lanes'][k]['wall_median']
    assert 0<v<10
    y=136+77*i
    text(33,y,name,26,ink,600 if i==0 else 400)
    text(681,y,f'{v:.2f} s',26,ink,600 if i==0 else 400,'end')
    s.append(f'<rect x="{origin}" y="{y+12}" width="{v*span/10:.3f}" height="19" fill="{c}"/>')
s.append(f'<path d="M{origin} 326h{span}" stroke="#B5BAB7" fill="none"/>')
for tick in (0,2,4,6,8,10):
    x=origin+tick*span/10
    s.append(f'<path d="M{x:.2f} 326v7" stroke="#B5BAB7"/>')
    text(f'{x:.2f}',357,str(tick),24,muted,400,'middle')
r=d['results'][d['control']]
text(33,395,f"{r['paired_wall_ratio']:.2f}× · paired 95% interval {r['ci95'][0]:.2f}–{r['ci95'][1]:.2f}×",28,primary,600)
text(33,425,'Median seconds · lower is better · 12 matched blocks',24,muted)
s+=['</g>','</svg>']
a.output.write_text('\n'.join(s)+'\n')
