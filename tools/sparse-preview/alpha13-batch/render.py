#!/usr/bin/env python3
"""Render a self-contained, readable forest plot and adjacent exact metrics."""
import html,json,math,sys
from pathlib import Path

out=Path(sys.argv[1])
refs=[('London Timelapse',Path(sys.argv[2]))]
if len(sys.argv)>3: refs.append(('Rhine Falls · encode 2',Path(sys.argv[3])))
rows=[]
for label,file in refs:
    s=json.loads(file.read_text())
    f=s['conservative']; q=s['paired'][f]
    assert s['exploratory_gate'] and q['ci95'][0]>1
    assert len(q['pairs'])==12
    rows.append((label,f,q['ratio'],*q['ci95'],s['wall_median_s']['rattle'],s['wall_median_s'][f],s['p95_s']['rattle'],s['p95_s'][f]))
w=720; x0,x1=47,665; y_top=171; stride=105
bottom=y_top+stride*len(rows)+28; h=bottom+112
minx=.95; maxx=max(2.,math.ceil(max(q[4] for q in rows)*4)/4)
def xpos(t):return x0+(t-minx)/(maxx-minx)*(x1-x0)
a=['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img" aria-labelledby="head desc">'%(w,h,w,h)]
def add(s):a.append(s)
def tx(x,y,s,size=24,fill='#171717',weight=400,anchor='start'):
    add(f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{html.escape(s)}</text>')
def line(x1,y1,x2,y2,c,width=2,dash=''):
    ds=f' stroke-dasharray="{dash}"' if dash else ''
    add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{c}" stroke-width="{width}"{ds}/>')
add('<title id="head">Rattle batch preview vs optimized FFmpeg 9.1</title>')
add('<desc id="desc">'+html.escape('; '.join(f'{r[0]}: {r[2]:.2f}×, 95% interval {r[3]:.2f} to {r[4]:.2f}×. Same 4K file, two overlapping 1080p jobs.' for r in rows))+'</desc>')
add('<rect width="100%" height="100%" fill="#FFFFFF"/>')
add('<g font-family="DejaVu Sans,Arial,Helvetica,sans-serif" style="font-variant-numeric:tabular-nums">')
tx(47,55,'Batch preview vs FFmpeg 9.1',35,weight=650)
tx(47,94,'Same 4K source · two overlapping 1080p jobs',24,fill='#404040')
tx(47,125,'Same union optimization and four logical CPUs',24,fill='#404040')
line(47,143,665,143,'#D8D8D4')
last_y=y_top+stride*(len(rows)-1)+48
for i,(label,lane,point,lo,hi,*_) in enumerate(rows):
    y=y_top+i*stride
    tx(47,y,label,26,weight=600);tx(665,y,f'{point:.2f}×  [{lo:.2f}–{hi:.2f}]',25,weight=600,anchor='end')
    yy=y+48
    line(xpos(1),y+27,xpos(1),min(y+76,bottom),'#747774',1.9,'5 6')
    line(xpos(lo),yy,xpos(hi),yy,'#1F6F5F',4)
    for z in (lo,hi):line(xpos(z),yy-10,xpos(z),yy+10,'#1F6F5F',3)
    add(f'<circle cx="{xpos(point):.2f}" cy="{yy}" r="9" fill="#1F6F5F" stroke="#FFFFFF" stroke-width="2"/>')
line(xpos(1),bottom,xpos(maxx),bottom,'#969A95',1.7)
for tick in [x/4 for x in range(4,int(maxx*4)+1) if x%2==0]:
    xx=xpos(tick);line(xx,bottom,xx,bottom+8,'#969A95',1.5)
    tx(round(xx),bottom+35,f'{tick:.1f}×',24,fill='#404040',anchor='middle')
tx(47,bottom+72,'Median paired speedup · 95% bootstrap interval',24,fill='#404040')
tx(47,bottom+104,'12 balanced blocks per clip · 1.0× means equal',24,fill='#404040')
add('</g></svg>')
out.write_text('\n'.join(a)+'\n')
table=['| Clip | FFmpeg lane | FFmpeg / Rattle wall median (s) | FFmpeg / Rattle p95 (s) | Paired speedup (95% CI) |',
       '|---|---|---:|---:|---:|']
for label,lane,point,lo,hi,rm,fm,rp,fp in rows:table.append(f'| {label} | `{lane}` | {fm:.2f} / {rm:.2f} | {fp:.2f} / {rp:.2f} | **{point:.2f}×** ({lo:.2f}–{hi:.2f}) |')
out.with_suffix('.md').write_text('\n'.join(table)+'\n\nSpeedup is the median of within-block FFmpeg/Rattle ratios; the displayed seconds are separate lane statistics. Same original pixels and source PTS were required on every run. This is a 4K H.264 preview batch, not transcoding or a broad claim.\n')
