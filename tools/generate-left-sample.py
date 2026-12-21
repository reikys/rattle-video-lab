#!/usr/bin/env python3
"""Generate deterministic, explicitly LEFT-sited planar I420; padding is not image data."""
import argparse
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("output",type=Path)
a=p.parse_args()
with a.output.open("xb") as f:
    for plane,(w,h,s) in enumerate(((3840,2160,4096),(1920,1080,2048),(1920,1080,2048))):
        rows=tuple(bytes((16+((x*(13+6*plane)+y*(11+4*plane)+37*plane)%220) for x in range(w)))
                   + bytes((233^plane,))*(s-w) for y in range(220))
        for y in range(h):
            f.write(rows[y%len(rows)])
