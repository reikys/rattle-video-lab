import hashlib, json, sys
from pathlib import Path
source, dest = map(Path,sys.argv[1:])
assert source.stat().st_size==12441600
plane_sizes=((3840,2160,4096),(1920,1080,2048),(1920,1080,2048))
h=hashlib.sha256()
with source.open('rb') as s, (dest/'one-4k-center-padded.i420').open('xb') as p:
 for i,(w,rows,stride) in enumerate(plane_sizes):
  for row in range(rows):
   y=s.read(w)
   assert len(y)==w
   padded=y+bytes([(0xA5+17*i+row)%256])*(stride-w)
   p.write(padded);h.update(padded)
 assert not s.read(1)
meta={'width':3840,'height':2160,'pixel_format':'I420','chroma_location':'center','row_stride_bytes':[4096,2048,2048],'frames':1,'sha256':h.hexdigest()}
(dest/'padded-fixture.json').write_text(json.dumps(meta,indent=2)+'\n')
