"""Generate SVG directly from the two public paired summary files."""
import argparse,json,math,html
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--evidence',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
def text(x,y,s,size=17,fill='#171717',weight=400,anchor='start'):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{html.escape(s)}</text>')
def line(x,y,u,v,c='#E4E7E5',w=1,dash=''):
    return f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{c}" stroke-width="{w}"{dash}/>'
groups=[]
for name,label in [('train','Jasper railway'),('leopard','Leopard at Mount Kenya')]:
    s=json.loads((a.evidence/name/'summary.json').read_text())
    assert s['output_verified']
    group=[]
    for k,lane in [('parallel22','2 jobs × 2 threads'),('parallel41','4 jobs × 1 thread')]:
        q=s['comparisons'][k]
        lo,hi=q['ci95'];m=q['paired_median_ratio']
        assert len(q['pair_ratios'])==12 and 0<lo<=m<=hi
        group.append((lane,lo,m,hi))
    groups.append((label,group))
flat=[row for _,g in groups for row in g]
xmin=math.floor(min(1,min(z[1] for z in flat))/.1)*.1
xmax=math.ceil(max(1,max(z[3] for z in flat))/.1)*.1
if xmax-xmin<.3:xmax=xmin+.3
x=lambda v:183+(v-xmin)/(xmax-xmin)*285
h=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 450" role="img" aria-labelledby="title desc">',
   '<title id="title">Alpha.9 versus bounded parallel FFmpeg</title>',
   '<desc id="desc">Paired end-to-end speed ratios and 95 percent intervals on two known clips. Exact video output and presentation timestamps match. One is equal speed.</desc>',
   '<rect width="500" height="450" fill="white"/>',
   '<g font-family="system-ui, sans-serif" style="font-variant-numeric:tabular-nums">',
   text(24,44,'Alpha.9 vs. parallel FFmpeg',26,weight=650),
   text(24,74,'Dual 1080p + 540p output · four logical CPUs',17,'#5E6462'),
   text(24,105,'Paired speed ratio with 95% interval',19,weight=600),
   line(x(1),140,x(1),351,'#646B68',1.6,' stroke-dasharray="4 4"'),
   text(x(1),134,'Equal speed',16,'#5E6462',400,'middle')]
for gi,(title,rows) in enumerate(groups):
    y0=(160,263)[gi]
    h.append(text(24,y0,title,19,weight=650))
    for ri,(label,lo,m,hi) in enumerate(rows):
        y=y0+33+29*ri
        h += [text(24,y+5,label,16,'#363B39'),
              line(x(lo),y,x(hi),y,'#1F6F5F',3),
              line(x(lo),y-5,x(lo),y+5,'#1F6F5F',1.4),
              line(x(hi),y-5,x(hi),y+5,'#1F6F5F',1.4),
              f'<circle cx="{x(m):.3f}" cy="{y}" r="5.0" fill="#1F6F5F"/>']
h.extend([line(183,352,468,352,'#A3AAA6')])
for j in range(round((xmax-xmin)/.1)+1):
    v=round(xmin+j*.1,2)
    h += [line(x(v),352,x(v),358,'#A3AAA6'),text(x(v),376,f'{v:.1f}×',15,'#5E6462',400,'middle')]
h.extend([text(24,411,'Right of equal speed favors alpha.9.',16,'#5E6462'),
          text(24,433,'12 paired runs per clip; both outputs and PTS matched.',16,'#5E6462'),'</g></svg>'])
a.out.write_text('\n'.join(h)+'\n')
