#!/usr/bin/env python3
"""Render exact sealed-build, paired 4-CPU results as a GitHub-inline SVG and CSV."""
import argparse
import csv
import json
from html import escape
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('iss',type=Path)
p.add_argument('sdo',type=Path)
p.add_argument('out_dir',type=Path)
a=p.parse_args()
records=[]
for name,path in [('ISS Earth observation',a.iss),('SDO solar observation',a.sdo)]:
    q=json.loads(path.read_text())
    if not(q['label'].startswith('Exact private sealed alpha.12 build') and q['gate'] and q['output_verified']):
        raise ValueError(f'Not a passing exact candidate measurement: {path.name}')
    b=q['strongest']; c=q['comparisons'][b]; first=q['lanes']['candidate']; second=q['lanes'][b]
    baseline=q['comparisons']['rattle']
    records.append((name,b,c,first,second,baseline,q['lanes']['rattle']))
a.out_dir.mkdir(parents=True,exist_ok=True)
I='#171717'; G='#5E6462'; T='#1F6F5F'; B='#C6CECA'; S='#E4E7E5'
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 733" role="img" aria-labelledby="title desc">',
     '<title id="title">Rattle Video Lab versus optimized FFmpeg 9.1</title>',
     '<desc id="desc">Two 60-second 4K input clips, 32 requested times and two preview resolutions. Lower measured wall time is better; comparison uses four CPUs and exact matching output.</desc>',
     '<rect width="1000" height="733" fill="white"/>',
     '<g font-family="system-ui, -apple-system, Segoe UI, Arial, sans-serif">']
def txt(x,y,body,sz=25,weight=400,fill=I,anchor='start'):
    svg.append(f'<text x="{x}" y="{y}" fill="{fill}" font-size="{sz}" font-weight="{weight}" text-anchor="{anchor}">{escape(body)}</text>')
def rect(x,y,w,h,f):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}"/>')
txt(51,59,'4K H.264 previews, end to end',43,650)
txt(51,105,'Rattle Video Lab vs. optimized FFmpeg 9.1',29,500,G)
txt(51,143,'32 timestamps → 1080p + 540p  ·  file input to completed outputs',23,400,G)
limit=max(r[4]['median_s'] for r in records)*1.13
for idx,(name,_,speed,new,ff,_,old) in enumerate(records):
    top=218+idx*209
    txt(51,top,name,30,650)
    v=speed['paired_median_ratio']; lo,hi=speed['ci95']
    txt(947,top,f'{v:.2f}× faster',37,680,T,'end')
    txt(947,top+35,f'Paired 95% CI {lo:.2f}–{hi:.2f}×',22,450,G,'end')
    xpos=245; avail=630
    for j,(tag,val,col) in enumerate([('Rattle',new['median_s'],T),('FFmpeg 9.1',ff['median_s'],B)]):
        y=top+75+j*57; w=val/limit*avail
        txt(51,y+16,tag,25,600 if j==0 else 450)
        rect(xpos,y-6,w,29,col)
        txt(xpos+w+14,y+17,f'{val:.2f} s',27,650)
    if idx==0: rect(51,top+174,896,1,S)
rect(51,623,896,1,S)
txt(51,663,'Same 4 logical CPUs · 12 paired blocks per clip · median wall time',23,500,G)
txt(51,700,'Pixel bytes and PTS matched in every measured run. Lower wall time is better.',22,400,G)
svg+=['</g>','</svg>']
(a.out_dir/'cfr24-vs-ffmpeg.svg').write_text('\n'.join(svg)+'\n')
with (a.out_dir/'cfr24-vs-ffmpeg.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['clip','lane','median_wall_s','p95_wall_s','cpu_s_median','median_of_max_child_rss_kib',
                     'timestamp_selections_per_s','paired_speedup_vs_this_lane','ci95_lo','ci95_hi'])
    for name,b,sp,new,ff,oldsp,old in records:
        for label,lane,c in [('Rattle alpha.12 CFR24',new,None),(f'FFmpeg 9.1 {b}',ff,sp),('Rattle alpha.11',old,oldsp)]:
            writer.writerow([name,label,lane['median_s'],lane['p95_s'],lane['cpu_s'],lane['max_child_rss_kib'],
                             lane['output_fps'],*([c['paired_median_ratio'],*c['ci95']] if c else ['','',''])])
