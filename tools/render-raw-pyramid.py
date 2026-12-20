"""Render the independent alpha.6 raw pyramid package runs as an accessible SVG."""
from pathlib import Path
import html,json
root=Path(__file__).resolve().parents[1]
d={k:json.loads((root/'evidence/raw-pyramid'/f'{k}-summary.json').read_text()) for k in ('bbb','rheinfall')}
ink='#171717'; secondary='#5b635f'; teal='#1f6f5f'; rule='#e4e7e5'
items=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 590" role="img" aria-labelledby="title description"><title id="title">4K raw to two resolutions in one read</title><desc id="description">Packaged alpha.6 compared with FFmpeg 9.1. Big Buck Bunny: 3.29 and 1.46 times under one and four logical CPUs. Rheinfall: 2.42 and 1.36 times. Every output matches byte for byte.</desc><rect width="1080" height="590" fill="white"/>']
def t(x,y,s,z=24,c=ink,w=400,a='start'):
    items.append(f'<text x="{x}" y="{y}" fill="{c}" font-size="{z}" font-family="system-ui, sans-serif" font-weight="{w}" text-anchor="{a}">{html.escape(s)}</text>')
def l(x,y,X,Y,c=rule,w=1):items.append(f'<line x1="{x}" y1="{y}" x2="{X}" y2="{Y}" stroke="{c}" stroke-width="{w}"/>')
def X(n):return round(351+116*n,2)
t(55,64,'RATTLE VIDEO LAB / PACKAGED RAW CASCADE',23,teal,700)
t(55,125,'4K to 1080p and 540p in one read',46,ink,700)
t(55,176,'Rattle alpha.6 versus FFmpeg 9.1 · same CENTER I420 input and outputs',25,secondary)
l(55,204,1025,204,rule,2)
t(55,243,'Independent content',24,secondary,700)
t(385,243,'Paired speed ratio vs FFmpeg 9.1',24,secondary,700)
t(1027,243,'Speedup',23,secondary,700,'end')
for v in [1,2,3,4,5]:
    l(X(v),266,X(v),475,'#92a59c' if v==1 else rule,2 if v==1 else 1)
    t(X(v),508,f'{v:g}×',20,secondary,400,'middle')
for i,(nick,name,b,lab) in enumerate([
 ('bbb','Big Buck Bunny','2','1 logical CPU'),('rheinfall','Rheinfall','2','1 logical CPU'),
 ('bbb','Big Buck Bunny','2,3,4,5','4 logical CPUs'),('rheinfall','Rheinfall','2,3,4,5','4 logical CPUs')]):
    row=d[nick][b]; val=row['paired_median_ratio']; lo,hi=row['paired_ci95']; y=283+60*i
    c=teal if b=='2' else '#51645d'
    t(55,y+1,name,25,c,700)
    t(55,y+25,lab,19,secondary)
    l(X(lo),y,X(hi),y,c,4)
    for u in (lo,hi):l(X(u),y-6,X(u),y+6,c,2)
    items.append(f'<circle cx="{X(val)}" cy="{y}" r="8" fill="{c}"/>')
    t(1027,y+8,f'{val:.2f}×',27,c,700,'end')
l(55,534,1025,534,rule)
t(55,565,'95% paired intervals · 10 pairs per row · byte-identical · raw only, not H.264.',22,secondary)
items.append('</svg>')
(root/'assets/raw-center-pyramid.svg').write_text('\n'.join(items)+'\n')
