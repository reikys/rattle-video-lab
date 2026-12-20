#!/usr/bin/env python3
"""Render audited exact archive timing as an accessible small screen chart."""
import html
import json
import math
from pathlib import Path
import sys

INK='#171717'; SECOND='#5E6462'; TEAL='#1F6F5F'; STRUCT='#E4E7E5'; BASE='#9D9F9B'
NAMES={'leopard':('Leopard · untouched check','leopard'),
       'train':('Jasper railway · retest','railway'),
       'falls':('Athirapally Falls · retest','waterfall')}
W,H=680,637
X=50
AX=50
BW=445

def render(data):
    assert [q['clip'] for q in data]==['leopard','train','falls']
    assert all(q['passed_identity'] is True and q['n_pairs']==12 and
               q['scope'].startswith('exact mixed archive') for q in data)
    biggest=max(max(q['native']['wall_median_s'],q['cli']['wall_median_s']) for q in data)
    axis=math.ceil(biggest/2)*2
    assert 4<=axis<=16
    k=BW/axis
    lines=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
           '<title id="title">End-to-end latency for seven indexed 4K LEFT previews</title>',
           '<desc id="desc">Median seconds and paired 95% intervals. First row untouched; remaining rows are retests. FFmpeg is the fastest pre-registered exact CLI lane.</desc>',
           f'<rect width="{W}" height="{H}" fill="#fff"/>']
    def t(y,txt,size=24,x=X,fill=INK,weight=400,anchor='start'):
        esc=html.escape(txt)
        lines.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{esc}</text>')
    def bar(x,y,w,h,color):
        lines.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{color}"/>')
    def rule(x,y,end,ye,stroke=STRUCT):
        lines.append(f'<line x1="{x}" y1="{y}" x2="{end}" y2="{ye}" stroke="{stroke}" stroke-width="1"/>')
    lines.append('<g font-family="Arial, Helvetica, Inter, Liberation Sans, DejaVu Sans, sans-serif" style="font-variant-numeric:tabular-nums">')
    t(48,'4K LEFT indexed previews',33,weight=650)
    t(82,'Seven frames · two outputs · matching pixels and PTS',22,fill=SECOND)
    bar(X,109,21,13,BASE);t(122,'Optimized FFmpeg 9.1 CLI',23,x=X+32)
    bar(373,109,21,13,TEAL);t(122,'Rattle Video Lab',23,x=405)
    rule(X,143,W-X,143)
    alt=[]
    for j,z in enumerate(data):
        y=180+132*j
        title,short=NAMES[z['clip']]
        native=z['native']['wall_median_s']; stock=z['cli']['wall_median_s']
        est=z['speedup']['paired_speedup']; lo,hi=z['speedup']['ci95']
        assert 0<lo<=est<=hi and 0<native and 0<stock
        t(y,title,25,weight=620)
        for val,at,hue in [(stock,y+12,BASE),(native,y+42,TEAL)]:
            bar(AX,at,val*k,21,hue)
            t(at+18,f'{val:.2f} s',23,x=AX+val*k+12)
        t(y+98,f'Paired ratio {est:.2f}× (95% CI {lo:.2f}–{hi:.2f})',22,fill=SECOND)
        alt.append(f'{short}: {native:.2f} seconds Rattle versus {stock:.2f} seconds FFmpeg')
        if j!=2:rule(X,y+112,W-X,y+112)
    rule(AX,560,W-X,560)
    t(591,'Median file-to-file time · lower is better',22,fill=SECOND)
    t(620,'12 balanced pairs per clip · four logical CPUs',22,fill=SECOND)
    lines.append('</g></svg>')
    return '\n'.join(lines)+'\n', '; '.join(alt)

if __name__=='__main__':
    src,dst=map(Path,sys.argv[1:])
    svg,alt=render(json.loads(src.read_text()))
    dst.write_text(svg)
    print(alt)
