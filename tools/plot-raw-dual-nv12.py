"""Draw the FFmpeg/Rattle paired wall-time ratios and 95% bootstrap intervals."""
import json
import sys
from pathlib import Path

p = Path(sys.argv[1])
data, replay = (json.loads(f.read_text()) for f in (p, p.with_name("replay-summary.json")))
x = lambda ratio: 50 + 620 * (ratio - 0.7) / 1.3
parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="480" viewBox="0 0 720 480" role="img" aria-labelledby="title desc">',
         '<title id="title">Raw NV12 speed against tuned FFmpeg, initial and replay</title>',
         '<desc id="desc">FFmpeg 9.1 divided by Rattle. 2160p Demo: 1.32 and 1.28 across runs, both above parity with 95% intervals. Cloud: 1.33 initially and 1.10 on replay, not confirmed above parity. Cloud p95 was slower.</desc>',
         '<rect width="720" height="480" rx="16" fill="white" stroke="#e4e7e5"/>',
         '<g font-family="DejaVu Sans, sans-serif" fill="#171717">']
def label(a,b,t,size=23,color='#171717',weight=400,anchor='start'):
    parts.append(f'<text x="{a}" y="{b}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{t}</text>')
def line(a,b,c,d,color='#e4e7e5',width=1,dash=''):
    parts.append(f'<line x1="{a:.1f}" y1="{b}" x2="{c:.1f}" y2="{d}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>')
label(38,45,'4K raw to 1080p + 540p NV12',33,weight=700)
label(38,82,'End-to-end speed vs tuned FFmpeg 9.1',25,'#5e6462')
for a,b in [(155,206),(274,325),(342,352)]:
    line(x(1),a,x(1),b,'#7a807e',2,'6 5')
for name,title,y in [('florian','2160p Demo',158),('cloud','Cloud timelapse',277)]:
    label(38,y-30,title,25,weight=600)
    for j,(record,run) in enumerate(((data,'Initial'),(replay,'Replay'))):
        yy=y+40*j
        group=record[name]
        s=group['matched'][group['conservative']]
        v=s['speedup'];lo,hi=s['ci95']
        color='#1f6f5f' if name=='florian' else '#5e6462'
        line(x(.7),yy,x(2),yy)
        line(x(lo),yy,x(hi),yy,color,4)
        parts.append(f'<circle cx="{x(v):.1f}" cy="{yy}" r="7" fill="{color}" stroke="white" stroke-width="2"/>')
        label(38,yy+24,run,20,'#5e6462')
        label(682,yy+24,f'{v:.2f}×  [{lo:.2f}–{hi:.2f}]',22,color,700,'end')
line(x(.7),352,x(2),352,'#b2b8b6')
for value in [.75,1,1.25,1.5,1.75,2]:
    line(x(value),352,x(value),358,'#b2b8b6')
    label(x(value),382,f'{value:g}×',22,'#5e6462',anchor='middle')
label(38,419,'95% paired intervals · 12 blocks per input per run',23,'#5e6462')
label(38,454,'Cloud p95 was slower in both runs.',23,'#a13c2c')
parts.extend(['</g>','</svg>'])
Path(sys.argv[2]).write_text('\n'.join(parts)+'\n')
