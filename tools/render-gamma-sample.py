#!/usr/bin/env python3
"""Render first-frame luma from the untouched synthetic sample in a candidate bundle."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse, hashlib, json, subprocess
from html import escape

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("bundle", type=Path, help="unpacked candidate containing bin/ and sample/")
p.add_argument("--svg",type=Path,default=Path(__file__).resolve().parents[1]/"assets/gamma-sample.svg")
a=p.parse_args()
bundle=a.bundle.resolve(strict=True)
exe=bundle/"bin/rattle-video-lab"
sample=bundle/"sample/sample-i420.yuv"
lut=bundle/"sample/gamma08.lut"
with TemporaryDirectory(dir=a.svg.resolve().parent) as wd:
    args=[exe, "--input",sample,"--width","8","--height","4","--json"]
    plain=json.loads(subprocess.check_output([*args,"--output","sample-output.nv12"],cwd=wd,text=True))
    actual=json.loads(subprocess.check_output([*args,"--output","gamma-output.nv12","--luma-lut",lut,"--range-full"],cwd=wd,text=True))
    assert all(rep["status"]=="ok" and rep["frames"]==3 for rep in (plain,actual))
    checked={f:hashlib.sha256((Path(wd)/f).read_bytes()).hexdigest() for f in ("sample-output.nv12","gamma-output.nv12")}
    manifest=dict(line.strip().split()[::-1] for line in (bundle/"sample/expected-output.sha256").read_text().splitlines())
    assert all(manifest[k]==v for k,v in checked.items())
    before=(Path(wd)/"sample-output.nv12").read_bytes()[:32]
    after=(Path(wd)/"gamma-output.nv12").read_bytes()[:32]
assert before == sample.read_bytes()[:32]
assert after == before.translate(lut.read_bytes())
i=max(range(32),key=lambda k:after[k]-before[k])
desc=f"Synthetic sample, first 8 by 4 frame. Highlighted luma code value changes from {before[i]} to {after[i]} under the full-range gamma look-up table."
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="460" height="232" viewBox="0 0 460 232" role="img" aria-labelledby="t desc">',
     '<title id="t">One sample frame, before and after the lookup table</title>',f'<desc id="desc">{escape(desc)}</desc>',
     '<rect width="460" height="232" fill="#fff"/>','<g font-family="Arial, Liberation Sans, sans-serif">']
def text(x,y,s,size=15,color="#5E6462",bold=False):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}">{escape(s)}</text>')
text(24,31,"What the luma LUT changes",23,"#171717",True)
text(24,57,"First frame · bundled 8×4 synthetic sample",15)
for x,label,values in ((24,"Plain NV12",before),(252,"Gamma 0.8 + NV12",after)):
    text(x,87,label,16,"#171717",True)
    for j,v in enumerate(values):
        shade=f"#{v:02x}{v:02x}{v:02x}"
        svg.append(f'<rect x="{x+(j%8)*23}" y="{98+(j//8)*19}" width="22" height="18" fill="{shade}"/>')
    svg.append(f'<rect x="{x+(i%8)*23-1}" y="{97+(i//8)*19}" width="24" height="20" fill="none" stroke="#1F6F5F" stroke-width="2.2"/>')
text(24,198,f"Highlighted luma code value: {before[i]} → {after[i]} (0–255)",16,"#1F6F5F",True)
text(24,219,"Gray tiles show luma only; both file hashes match the bundle.",15)
svg.extend(["</g>","</svg>"])
a.svg.write_text("\n".join(svg)+"\n")
print(json.dumps(actual,separators=(",",":")))
