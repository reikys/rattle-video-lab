#!/usr/bin/env python3
"""Render paired estimates with a 1x parity line and actual medians."""
import json,math,sys
from pathlib import Path
d=Path(sys.argv[1]); p=Path(sys.argv[2])
rows=[]
for sample,label in [('32','32 timestamps across 60 seconds'),('7','Seven late timestamps')]:
 s=json.loads((d/f'{sample}-summary.json').read_text())['result']
 f=s['strongest']; q=s['comparisons'][f]
 assert s['output_verified'] and s['gate'] and len(q['pair_ratios'])==12
 rows.append((label,q['paired_median_ratio'],*q['ci95'],s['lanes']['rattle']['median_s'],s['lanes'][f]['median_s']))
hi=max(1.5,math.ceil(max(r[3] for r in rows)*10)/10)
s0=23;s1=574
x=lambda a: s0+(a-1)*(s1-s0)/(hi-1)
def text(x,y,size,s,color='#171717',weight=400,end=False):
 return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{"end" if end else "start"}">{s}</text>'
accent='#1F6F5F';muted='#5E6462';rule='#D8D8D4'
a=['<svg xmlns="http://www.w3.org/2000/svg" width="600" height="342" viewBox="0 0 600 342" role="img" aria-labelledby="title desc">',
 '<title id="title">Two matched preview workloads on the same 60-second source</title>',
 '<desc id="desc">Paired speed ratios and 95 percent ranges for 32 spread timestamps and 7 late timestamps. Exact dual raw output and presentation timestamps.</desc>',
 '<rect width="600" height="342" fill="#FFF"/>',
 '<g font-family="Arial,Helvetica,Liberation Sans,sans-serif">',
 text(23,30,17,'Rattle Video Lab alpha.11 · matched FFmpeg 9.1',muted,600),
 text(23,66,26,'Previewing a 60-second 4K video',weight=700),
 text(23,94,17,'NASA SDO · 1080p + 540p raw outputs · CENTER',muted)]
for idx,(label,ratio,lower,upper,ra,ff) in enumerate(rows):
 y=125+idx*86
 a+= [text(23,y,17,label,weight=600),
      text(574,y,17,f'{ratio:.2f}× [{lower:.2f}–{upper:.2f}]',accent,700,True),
      text(23,y+24,16,f'Median {ra:.2f} s vs {ff:.2f} s',muted),
      f'<path d="M{s0} {y+44}H{s1} M{s0} {y+34}v20" stroke="{rule}" stroke-width="2"/>',
      f'<path d="M{x(lower):.2f} {y+44} H{x(upper):.2f}" stroke="{accent}" stroke-width="4"/>',
      f'<circle cx="{x(ratio):.2f}" cy="{y+44}" r="5.5" fill="{accent}"/>']
a += [text(23,282,16,'1× parity',muted),text(574,282,16,f'{hi:.1f}×',muted,end=True),
      f'<path d="M23 299H574" stroke="{rule}"/>',text(23,322,16,'95% paired intervals · 12 blocks per task · same pixels and PTS',muted),'</g></svg>']
p.write_text('\n'.join(a)+'\n')
