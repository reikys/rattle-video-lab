"""Draw the actual named alpha.17 vs the strongest tested FFmpeg comparator."""
from pathlib import Path
import json, sys
data=json.loads(Path(sys.argv[1]).read_text())
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="500" viewBox="0 0 720 500" role="img" aria-labelledby="title desc">',
 '<title id="title">4K gamma and two NV12 outputs vs tuned FFmpeg 9.1</title>',
 '<desc id="desc">Paired end-to-end speed: Cloud 1.45, 2160p Demo 1.46, Rhine aerial holdout 1.44. All paired 95% intervals exclude parity.</desc>',
 '<rect width="720" height="500" rx="16" fill="white" stroke="#e4e7e5"/>',
 '<g font-family="DejaVu Sans, sans-serif" fill="#171717">']
x=lambda q:50+620*(q-.9)/.85
def label(a,b,t,n=23,c='#171717',w=400,anchor='start'):
 parts.append(f'<text x="{a}" y="{b}" font-size="{n}" fill="{c}" font-weight="{w}" text-anchor="{anchor}">{t}</text>')
def line(a,b,c,d,col='#e4e7e5',w=1,dash=''):
 parts.append(f'<line x1="{a:.1f}" y1="{b}" x2="{c:.1f}" y2="{d}" stroke="{col}" stroke-width="{w}" stroke-dasharray="{dash}"/>')
label(38,47,'4K gamma + dual NV12 previews',32,w=700)
label(38,83,'End-to-end speed vs tuned FFmpeg 9.1',25,'#5e6462')
for k,name,y in [('cloud','Cloud timelapse',153),('florian','2160p Demo',246),('rhine-aerial','Rhine aerial · holdout',339)]:
 a=data[k];ref=a['conservative'];v=a['corners'][ref];r=v['speed'];lo,hi=v['ci95']
 label(38,y-24,name,24,w=650)
 label(682,y-24,f'{r:.2f}×  [{lo:.2f}–{hi:.2f}]',24,'#1f6f5f',700,'end')
 line(x(.9),y,x(1.75),y)
 line(x(1),y-10,x(1),y+12,'#7a807e',2,'4 3')
 line(x(lo),y,x(hi),y,'#1f6f5f',5)
 parts.append(f'<circle cx="{x(r):.1f}" cy="{y}" r="8" fill="#1f6f5f" stroke="white" stroke-width="2"/>')
 a,b=(1000*a['stats'][j]['median_s'] for j in ('rattle',ref))
 label(38,y+31,f'Rattle {a:.1f} ms  •  FFmpeg {b:.1f} ms',23,'#5e6462')
line(x(.9),402,x(1.75),402,'#b2b8b6')
for v in (1,1.25,1.5,1.75):
 line(x(v),402,x(v),410,'#b2b8b6')
 label(x(v),436,f'{v:g}×',23,'#5e6462',anchor='middle')
label(38,474,'95% paired intervals · 20 blocks per input',22,'#5e6462')
parts.extend(['</g>','</svg>'])
Path(sys.argv[2]).write_text('\n'.join(parts)+'\n')
