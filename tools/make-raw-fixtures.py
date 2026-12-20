#!/usr/bin/env python3
"""Build independent fixed packed-I420 examples and a portable expected checksum manifest."""
import argparse
import hashlib
import json
import math
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('directory',type=Path)
a=p.parse_args()
out=a.directory
out.mkdir(exist_ok=False,parents=True)
def hash_bytes(data):return hashlib.sha256(data).hexdigest()
def frame(w,h,seed):
    y_row=bytes((i*7+seed*11)%256 for i in range(w))
    rows=[y_row[s:]+y_row[:s] for s in range(0, min(w,23))]
    y=b''.join(rows[r%len(rows)] for r in range(h))
    cw,ch=w//2,h//2
    def uv(d):
        r=bytes((i*d+seed*19+17)%256 for i in range(cw))
        return b''.join(r[s:]+r[:s] for s in ((3*j+seed)%cw for j in range(ch)))
    return y,uv(5),uv(13)
def interleave(planes,lut=None):
    y,u,v=planes
    uv=bytearray(2*len(u))
    uv[0::2],uv[1::2]=u,v
    return (y.translate(lut) if lut is not None else y)+uv
def half(plane,w,h):
    o=bytearray()
    for row in range(0,h,2):
        q=row*w
        a,b=plane[q:q+w],plane[q+w:q+2*w]
        o.extend((x0+x1+y0+y1+2)//4 for x0,x1,y0,y1 in zip(a[::2],a[1::2],b[::2],b[1::2]))
    return o

lut=bytes(math.floor(255*(x/255)**0.8+0.5) for x in range(256))
assert hash_bytes(lut)=='42dbade51fac5e7b8e03f146882486f4cd7463c99c502677df12bdf4f16fe74b'
(out/'gamma08.lut').write_bytes(lut)
small=[frame(8,4,s) for s in (1,15,54)]
(out/'sample-i420.yuv').write_bytes(b''.join(b''.join(x) for x in small))
check={
    'sample-output.nv12':hash_bytes(b''.join(interleave(x) for x in small)),
    'gamma-output.nv12':hash_bytes(b''.join(interleave(x,lut) for x in small)),
}
large_y=hashlib.sha256();large_z=hashlib.sha256()
with (out/'sample-4k-i420.yuv').open('xb') as f:
    for seed in (9,31):
        planes=frame(3840,2160,seed)
        for plane in planes:f.write(plane)
        large_y.update(interleave(planes))
        for i,plane in enumerate(planes):
            w,h=(3840,2160) if i==0 else (1920,1080)
            large_z.update(half(plane,w,h))
check.update({'fanout/full-3840x2160.nv12':large_y.hexdigest(),'fanout/half-1920x1080.i420':large_z.hexdigest()})
(out/'expected-output.sha256').write_text(''.join(f'{sha}  {name}\n' for name,sha in check.items()))
(out/'fixture.json').write_text(json.dumps({'small':{'size':[8,4],'frames':3},'fanout':{'size':[3840,2160],'frames':2,'chroma':'CENTER'},
 'lut':{'gamma':0.8,'type':'numeric full-range luma code values','sha256':hash_bytes(lut)},'expected':check},indent=2)+'\n')
