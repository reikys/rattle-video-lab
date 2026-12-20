#!/usr/bin/env python3
"""Generate small exact, multi-frame I420 and NV12 fixture bytes independently."""
import hashlib
import json
import pathlib
import sys
out=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "build/alpha-nv12-fixture")
out.mkdir(parents=True,exist_ok=True)
width,height,frames=8,4,3
uv_size=(width//2)*(height//2)
i420,nv12=bytearray(),bytearray()
for frame in range(frames):
    y=bytes((x*17+frame*29)%256 for x in range(width*height))
    u=bytes((x*7+frame*19+31)%256 for x in range(uv_size))
    v=bytes((255-x*11-frame*23)%256 for x in range(uv_size))
    i420.extend(y+u+v)
    packed=bytearray(2*uv_size)
    packed[0::2],packed[1::2]=u,v
    nv12.extend(y+packed)
files={"fixture-i420.yuv":i420,"expected-nv12.yuv":nv12,"truncated-i420.yuv":i420[:-1]}
manifest={"width":width,"height":height,"frames":frames,"input_format":"yuv420p","output_format":"nv12","files":{}}
for name,data in files.items():
    (out/name).write_bytes(data)
    manifest["files"][name]={"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
(out/"fixture.json").write_text(json.dumps(manifest,indent=2)+"\n")
print(json.dumps(manifest,indent=2))
