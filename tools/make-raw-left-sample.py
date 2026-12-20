#!/usr/bin/env python3
"""Small-on-disk formula-generated LEFT I420 reference fixture."""
from pathlib import Path
import argparse
q=argparse.ArgumentParser(description=__doc__)
q.add_argument('directory',type=Path)
a=q.parse_args()
a.directory.mkdir(parents=True,exist_ok=True)
# Groups written directly in planar format, enough phase/row differences
# for a visible example and to exercise both rounding paths.
with (a.directory/'sample-left-4k.i420').open('xb') as f:
    for w,h,phase,span in ((3840,2160,0,220),(1920,1080,29,225),(1920,1080,63,225)):
        rows=[bytes(16+((x*3+y*7+phase+(x//8)*4)%span) for x in range(w)) for y in range(32)]
        for y in range(h):f.write(rows[y%32])
