#!/usr/bin/env python3
"""Render the sealed alpha.11 NASA result. No asserted values are typed in."""
import argparse
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("summary",type=Path)
parser.add_argument("out",type=Path)
args=parser.parse_args()
s=json.loads(args.summary.read_text())
assert s['gate'] and s['output_verified']
n=s['strongest']
v=s['comparisons'][n]
speed=v['paired_median_ratio']
lo,hi=v['ci95']
assert len(v['pair_ratios'])==12 and lo<=speed<=hi and lo>1
a=s['lanes']['rattle']['median_s']
b=s['lanes'][n]['median_s']
m=math.ceil(max(a,b))
ink='#171717';gray='#5E6462';teal='#1F6F5F';rule='#D8D8D4'
# SVG alignment is fixed-width by design; different metric magnitudes scale
# only the marks, not labels. QR-like decoration or external fonts omitted.
def txt(x,y,size,val,weight=400,fill=ink,anchor='start'):
 return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(val)}</text>'
bar0=30;barlen=465
sc=lambda x:bar0+barlen*x/m
s0=30;s1=570;end=max(1.7,math.ceil(hi*10)/10)
x=lambda a:s0+(s1-s0)*(a-1)/(end-1)
f=[
 '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="408" viewBox="0 0 600 408" role="img" aria-labelledby="title desc">',
 f'<title id="title">Rattle alpha.11: {speed:.2f}× on the SDO 32-timestamp CENTER preview</title>',
 f'<desc id="desc">Median {a:.2f} seconds for Rattle alpha.11 and {b:.2f} seconds for optimized FFmpeg 9.1; paired 95% interval {lo:.2f} to {hi:.2f}; raw pixel bytes and presentation timestamps match exactly.</desc>',
 '<rect width="600" height="408" fill="#FFF"/>',
 '<g font-family="Arial,Helvetica,Liberation Sans,sans-serif" style="font-variant-numeric:tabular-nums">',
 txt(30,36,18,'32 timestamps  /  dual raw preview',600,gray),
 txt(30,77,29,f'{speed:.2f}× against optimized FFmpeg 9.1',700),
 txt(30,103,18,'4K H.264 to 1080p + 540p · NASA SDO solar-observation fixture',400,gray),
 f'<path d="M30 121H570" stroke="{rule}"/>',
 txt(30,150,18,'Median wall time',600),
 txt(570,150,17,'Less is better',400,gray,'end'),
 txt(30,177,18,'Rattle Video Lab alpha.11',600),
 f'<path d="M30 193H{sc(a):.2f}" stroke="{teal}" stroke-width="12"/>',
 txt(570,200,20,f'{a:.2f} s',700,teal,'end'),
 txt(30,226,18,f'FFmpeg 9.1 · {n}',600),
 f'<path d="M30 242H{sc(b):.2f}" stroke="#929A96" stroke-width="12"/>',
 txt(570,249,20,f'{b:.2f} s',600,ink,'end'),
 f'<path d="M30 274H570" stroke="{rule}"/>',
 txt(30,298,17,'Paired speedup · 95% bootstrap interval',600),
 txt(570,298,17,f'{lo:.2f}–{hi:.2f}×',600,teal,'end'),
 f'<path d="M{s0} 329H{s1} M{s0} 317V339" stroke="{rule}" stroke-width="2"/>',
 f'<path d="M{x(lo):.2f} 329H{x(hi):.2f}" stroke="{teal}" stroke-width="4"/>',
 f'<circle cx="{x(speed):.2f}" cy="329" r="6" fill="{teal}"/>',
 txt(30,355,17,'1× parity',400,gray),
 txt(570,355,17,f'{end:.1f}×',400,gray,'end'),
 txt(30,389,17,'12 paired blocks · 4 logical CPUs · identical pixels and PTS',400,gray),
 '</g></svg>']
args.out.write_text('\n'.join(f)+'\n')
