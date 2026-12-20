#!/usr/bin/env python3
"""Actual packed I420 sample grid; no external images or synthetic claims."""
import argparse
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--input',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--reference',type=Path,required=True)
p.add_argument('--svg',type=Path,required=True)
a=p.parse_args()
src=a.input.read_bytes();native=a.output.read_bytes();ref=a.reference.read_bytes()
assert len(src)==12441600 and len(native)==3110400 and ref==native
def u(data,w,h,x,y):return data[w*h+y*(w//2)+x]
out=['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="640" viewBox="0 0 1280 640" role="img" aria-labelledby="title description">',
     '<title id="title">Exact LEFT I420 sample proof</title><desc id="description">Larger original U grid, actual resized U grid and zero byte difference from pinned FFmpeg.</desc>',
     '<rect width="1280" height="640" fill="#11202e"/>']
def text(x,y,t,s=26,c='#edf6fb'):
    out.append(f'<text x="{x}" y="{y}" fill="{c}" font-family="sans-serif" font-size="{s}">{t}</text>')
def tile(x,y,side,v,show=True):
    out.append(f'<rect x="{x}" y="{y}" width="{side-2}" height="{side-2}" rx="2" fill="rgb({v},{v},{v})"/>')
    if show:
        ink='#151d25' if v>125 else '#f5f8f9'
        out.append(f'<text x="{x+side/2}" y="{y+side*0.62}" text-anchor="middle" fill="{ink}" font-family="monospace" font-size="{max(15,side//3)}">{v}</text>')
text(46,62,'LEFT-SITED I420  /  VERIFIED SAMPLE',23,'#78e7c9')
text(46,122,'4K → 1080p without changing siting',44)
for x,t,sub in [(46,'Input U samples','3840 × 2160'),(454,'Rattle U samples','1920 × 1080'),(862,'Reference difference','FFmpeg 9.1 / SWS_AREA')]:
    text(x,185,t,29);text(x,223,sub,22,'#aac1d1')
for y in range(8):
    for x in range(8):tile(46+x*38,246+y*38,38,u(src,3840,2160,x,y))
for y in range(4):
    for x in range(4):
        v=u(native,1920,1080,x,y)
        tile(454+x*76,246+y*76,76,v)
        tile(862+x*76,246+y*76,76,abs(v-u(ref,1920,1080,x,y)))
text(46,586,'Bundled deterministic sample · cropped U code values · 0 different bytes across all planes',23,'#78e7c9')
out.append('</svg>')
a.svg.write_text('\n'.join(out)+'\n')
