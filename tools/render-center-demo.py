#!/usr/bin/env python3
"""Render a first-frame comparison from the frozen actual raw input and outputs."""
import argparse
import hashlib
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--input',required=True,type=Path)
p.add_argument('--rattle-output',required=True,type=Path)
p.add_argument('--ffmpeg-output',required=True,type=Path)
p.add_argument('--out',required=True,type=Path)
p.add_argument('--font',default='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
a=p.parse_args()
def first(path,w,h):
    y=w*h
    with path.open('rb') as f:
        data=f.read(y*3//2)
    if len(data)!=y*3//2:
        raise ValueError('Truncated first I420 frame')
    return data
def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def rgb(data,w,h):
    y=w*h;c=y//4
    fmt=lambda b, shape:Image.frombytes('L',shape,b)
    return Image.merge('YCbCr',(fmt(data[:y],(w,h)),
            fmt(data[y:y+c],(w//2,h//2)).resize((w,h),Image.Resampling.BILINEAR),
            fmt(data[y+c:],(w//2,h//2)).resize((w,h),Image.Resampling.BILINEAR))).convert('RGB')
source=first(a.input,3840,2160)
native=first(a.rattle_output,1920,1080)
gold=first(a.ffmpeg_output,1920,1080)
assert native==gold and sha(a.rattle_output)==sha(a.ffmpeg_output)
src=rgb(source,3840,2160)
dst=rgb(native,1920,1080)
g=rgb(gold,1920,1080)
image=Image.new('RGB',(1280,640),'#121d2a')
d=ImageDraw.Draw(image)
font=lambda n:ImageFont.truetype(a.font,n)
def text(x,y,t,n=24,fill='#edf6fb'):
    d.text((x,y),t,font=font(n),fill=fill)
mint='#79e8ca'
text(44,30,'RATTLE VIDEO LAB  /  CENTER I420',27,mint)
text(44,70,'4K → 1080p on real footage',44)
text(44,138,'ORIGINAL   3840 × 2160',24)
text(650,138,'RATTLE OUTPUT   1920 × 1080',24)
for x,im in [(44,src),(650,dst)]:
    image.paste(im.resize((586,330),Image.Resampling.LANCZOS),(x,174))
# Fixed patch zoom of actual I420-to-RGB pixels. Source patch has double
# sample count at same field of view. No superresolution or enhancement.
rect=(955,670,995,693)
orig=tuple(t*2 for t in rect)
for x,im,rect0,t in [(44,src,orig,'4K pixel crop'),(300,dst,rect,'1080p pixel crop')]:
    image.paste(im.crop(rect0).resize((108,62),Image.Resampling.NEAREST),(x,524))
    text(x+119,542,t,18)
delta=ImageChops.difference(dst,g)
assert delta.getbbox() is None
image.paste(delta.crop(rect).resize((108,62),Image.Resampling.NEAREST),(650,524))
text(770,531,'FFmpeg difference',20); text(770,561,'0 differing bytes',22,mint)
text(44,606,'Cloud timelapse · John Fowler (away) · CC BY 2.0 · Frame 120 · excerpt and crops',17,'#acbdc9')
image.save(a.out,optimize=True)
assert a.out.stat().st_size<1_000_000
