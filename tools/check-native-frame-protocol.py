#!/usr/bin/env python3
"""Test actual future native Rattle frame core (internal header protocol)."""
import pathlib
import struct
import subprocess
import sys
import tempfile
if len(sys.argv)!=2:
    raise SystemExit("usage: check-native-frame-protocol.py NATIVE_RATTLE_BINARY")
exe=str(pathlib.Path(sys.argv[1]).resolve(strict=True))
with tempfile.TemporaryDirectory(prefix="rvl-native-") as d:
    subprocess.run([sys.executable,str(pathlib.Path(__file__).resolve().parent/"make-nv12-fixture.py"),d],capture_output=True,check=True)
    folder=pathlib.Path(d)
    source=(folder/"fixture-i420.yuv").read_bytes()
    expected=(folder/"expected-nv12.yuv").read_bytes()
    header=lambda w,h: struct.pack("<4sHH",b"NV12",w,h)
    def execute(payload): return subprocess.run([exe],input=payload,capture_output=True,timeout=15)
    ok=execute(header(8,4)+source)
    assert ok.returncode==0 and ok.stdout==expected
    clean=execute(header(8,4))
    assert clean.returncode==0 and clean.stdout==b""
    bad=execute(header(7,4)+source)
    assert bad.returncode==3 and bad.stdout==b""
    short=execute(header(8,4)+source[:-1])
    assert short.returncode==5 and short.stdout==expected[:96]
    print("Native frame protocol matches actual multiframe bytes and rejects unsupported/truncated input.")
