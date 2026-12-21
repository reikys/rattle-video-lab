"""Draw the FFmpeg/Rattle paired wall-time ratios and 95% bootstrap intervals."""
import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text())
x = lambda ratio: 50 + 620 * (ratio - 0.75) / 1.25
parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="466" viewBox="0 0 720 466" role="img" aria-labelledby="title desc">',
         '<title id="title">Rattle makes two raw NV12 previews 1.32–1.33× faster</title>',
         '<desc id="desc">FFmpeg 9.1 divided by Rattle. Cloud: 1.33, interval 1.06 to 1.87. 2160p Demo: 1.32, interval 1.24 to 1.51. Cloud p95 was slower with Rattle.</desc>',
         '<rect width="720" height="466" rx="16" fill="white" stroke="#e4e7e5"/>',
         '<g font-family="DejaVu Sans, sans-serif" fill="#171717">']
def label(a,b,t,size=23,color='#171717',weight=400,anchor='start'):
    parts.append(f'<text x="{a}" y="{b}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{t}</text>')
def line(a,b,c,d,color='#e4e7e5',width=1,dash=''):
    parts.append(f'<line x1="{a:.1f}" y1="{b}" x2="{c:.1f}" y2="{d}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>')
label(38,45,'4K raw to 1080p + 540p NV12',33,weight=700)
label(38,82,'End-to-end speed vs tuned FFmpeg 9.1',25,'#5e6462')
for a,b in [(158,190),(265,297),(322,335)]:
    line(x(1),a,x(1),b,'#7a807e',2,'6 5')
for name,title,y in [('cloud','Cloud timelapse',175),('florian','2160p Demo',282)]:
    group=data[name]; ref=group['conservative']; s=group['matched'][ref]
    v=s['speedup'];lo,hi=s['ci95']
    label(38,y-26,title,25,weight=600)
    label(682,y-26,f'{v:.2f}×  [{lo:.2f}–{hi:.2f}]',24,'#1f6f5f',700,'end')
    line(x(.75),y,x(2),y)
    line(x(lo),y,x(hi),y,'#1f6f5f',5)
    parts.append(f'<circle cx="{x(v):.1f}" cy="{y}" r="8" fill="#1f6f5f" stroke="white" stroke-width="2"/>')
    a,b=(1000*group['lanes'][lane]['median_s'] for lane in ('rattle',ref))
    label(38,y+35,f'Rattle {a:.1f} ms  •  FFmpeg {b:.1f} ms',24,'#5e6462')
line(x(.75),335,x(2),335,'#b2b8b6')
for value in [.75,1,1.25,1.5,1.75,2]:
    line(x(value),335,x(value),341,'#b2b8b6')
    label(x(value),365,f'{value:g}×',22,'#5e6462',anchor='middle')
label(38,405,'95% paired intervals · 12 blocks per input',23,'#5e6462')
label(38,440,'Cloud p95: 152 ms vs 150 ms (slower)',23,'#a13c2c')
parts.extend(['</g>','</svg>'])
Path(sys.argv[2]).write_text('\n'.join(parts)+'\n')
