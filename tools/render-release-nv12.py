"""Render the verified release-to-release data to a repository-native SVG."""
from pathlib import Path
import html,json,math
ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'evidence/release-nv12/summary.json').read_text())
P=data['rows']
parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 680" role="img" aria-labelledby="title description"><title id="title">Release speed on the same workload</title><desc id="description">The same raw NV12 job was tested on all five published releases. Alpha.5 was 31.4 times as fast as alpha.1.</desc><rect width="1080" height="680" fill="white"/>']
def t(x,y,s,size=25,color='#171717',anchor='start',weight=400):
    parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="system-ui,DejaVu Sans,sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{html.escape(s)}</text>')
def line(xa,ya,xb,yb,c,w=1):
    parts.append(f'<path d="M{xa},{ya} L{xb},{yb}" fill="none" stroke="{c}" stroke-width="{w}"/>')
def x(v): return round(358+(math.log2(v)+.45)*60.5,2)
teal='#1f6f5f'; gray='#596260'; rules='#d4ded9'
t(54,52,'RATTLE VIDEO LAB   /   RELEASE COMPARISON',24,teal,weight=700)
t(54,111,'Release speed on the same workload',42,weight=700)
t(54,162,f"Alpha.5: {P['5']['gain']:.1f}× alpha.1 on the same raw NV12 job",32,teal,weight=700)
t(54,209,'960×540 I420 to NV12 · 24 frames · one logical Linux CPU',25,gray)
t(54,241,'Published binaries · 12 interleaved runs each · byte-identical output',24,gray)
line(54,264,1026,264,rules,2)
t(54,302,'Release',23,gray,weight=700);t(310,302,'Median ms',23,gray,'end',700)
t(357,302,'Speed vs alpha.1',23,gray,weight=700)
t(1026,302,'Ratio (95% CI)',23,gray,'end',700)
for value in [1,2,4,8,16,32,64]:
    pos=x(value); line(pos,327,pos,576,'#c6d8ce' if value==1 else '#e4e7e5',2 if value==1 else 1)
    t(pos,603,f'{value}×',18,gray,'middle')
for i,lane in enumerate(['1','2','3','4','5','FFmpeg']):
    y=343+43*i; r=P[lane]; c=teal if lane=='5' else '#273431'; bold=700 if lane=='5' else 400
    if lane=='FFmpeg':line(54,y-23,1026,y-23,'#e4e7e5')
    t(54,y+8,'FFmpeg 9.1' if lane=='FFmpeg' else f'alpha.{lane}',24,c,weight=bold)
    t(310,y+8,f"{r['median_ms']:.1f} ms",24,c,'end',bold)
    if lane!='1':
        line(x(r['lo']),y,x(r['hi']),y,c,3)
        for v in ['lo','hi']:line(x(r[v]),y-6,x(r[v]),y+6,c,2)
    parts.append(f'<circle cx="{x(r["gain"])}" cy="{y}" r="{7 if lane=="5" else 5.5}" fill="{c}"/>')
    label='1.00×  baseline' if lane=='1' else f"{r['gain']:.2f}×  ({r['lo']:.2f}–{r['hi']:.2f})"
    t(1026,y+8,label,24,c,'end',bold)
line(54,622,1026,622,rules)
t(54,652,'Paired speed ratios on a log2 scale. Raw NV12 only; no H.264, 4K resize, or encoder claim.',20,gray)
parts.append('</svg>')
(ROOT/'assets/release-nv12-comparison.svg').write_text('\n'.join(parts)+'\n')
