#!/usr/bin/env python3
"""Private multi-frame oracle. FFmpeg is a comparator, not a product dependency."""
import argparse
import hashlib
import json
import pathlib
import struct
import subprocess
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument("--ffmpeg", default="ffmpeg")
parser.add_argument("--require-version", help="Require an exact first-line FFmpeg version field")
parser.add_argument("--native", type=lambda p: str(pathlib.Path(p).resolve(strict=True)))
args = parser.parse_args()
version = subprocess.check_output([args.ffmpeg, "-version"], text=True).splitlines()[0]
if args.require_version and not version.startswith(f"ffmpeg version {args.require_version} "):
    parser.error("reference comparator must be the pinned FFmpeg build")
print(json.dumps({"ffmpeg_version":version}))

def fixture(w, h):
    y = w*h
    c = y//4
    inp, out = bytearray(), bytearray()
    for frame in range(3):
        data = bytes((i*13 + i//17 + frame*79) % 256 for i in range(y))
        u = bytes((i*5 + frame*33) % 256 for i in range(c))
        v = bytes((255-i*11-frame*47) % 256 for i in range(c))
        uv = bytearray(2*c)
        uv[0::2], uv[1::2] = u, v
        inp.extend(data+u+v)
        out.extend(data+uv)
    return bytes(inp), bytes(out)

def compare(expected, actual, name):
    if len(expected)!=len(actual):
        raise AssertionError(f"{name}: expected {len(expected)} bytes, got {len(actual)}")
    if expected != actual:
        idx=next(i for i,(a,b) in enumerate(zip(expected,actual)) if a!=b)
        raise AssertionError(f"{name}: byte {idx}: expected {expected[idx]}, got {actual[idx]}")

for w,h in ((2,2),(8,4),(66,34),(1920,1080)):
    inp,expected=fixture(w,h)
    with tempfile.TemporaryDirectory(prefix="rvl-ffmpeg-reference-") as tmp:
        source,out=pathlib.Path(tmp)/"input.yuv",pathlib.Path(tmp)/"result.yuv"
        source.write_bytes(inp)
        command=[args.ffmpeg,"-nostdin","-v","error","-threads","1","-filter_threads","1",
                 "-f","rawvideo","-pix_fmt","yuv420p","-video_size",f"{w}x{h}",
                 "-i",str(source),"-vf","format=nv12","-c:v","rawvideo","-threads:v","1",
                 "-f","rawvideo",str(out)]
        subprocess.run(command,capture_output=True,check=True,timeout=30)
        oracle=out.read_bytes()
    compare(expected,oracle,"FFmpeg")
    header=struct.pack("<4sHH",b"NV12",w,h)
    if args.native:
        actual=subprocess.run([args.native],input=header+inp,capture_output=True,check=True,timeout=30)
        compare(oracle,actual.stdout,"native")
        bad=subprocess.run([args.native],input=header+inp[:-1],capture_output=True,timeout=30)
        if bad.returncode==0: raise AssertionError("truncation falsely reported success")
        compare(expected[:2*w*h*3//2],bad.stdout,"native truncation (complete prefix)")
    print(json.dumps({"scope":f"{w}x{h}", "frames":3, "bytes":len(expected),
                      "sha256":hashlib.sha256(expected).hexdigest(),
                      "independent_ffmpeg_parity":True,
                      "native_parity":"passed" if args.native else "not run"}))
if args.native:
    for payload in (b"", b"NV12", struct.pack("<4sHH",b"BAD!",8,4),struct.pack("<4sHH",b"NV12",7,4)):
        bad=subprocess.run([args.native],input=payload,capture_output=True,timeout=15)
        if bad.returncode==0 or bad.stdout:
            raise AssertionError("malformed or unsupported input was accepted or produced bytes")
