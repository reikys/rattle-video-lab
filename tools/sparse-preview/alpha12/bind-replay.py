#!/usr/bin/env python3
"""Verify and bind public alpha.12 evidence identities to local replay inputs."""
import argparse
import hashlib
import json
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for name in ('identities','candidate','alpha11','ffmpeg','fixture','oracle','output'):
    p.add_argument(name,type=Path)
a=p.parse_args()
c=a.candidate.resolve()/'bin'
old=a.alpha11.resolve()/'bin'
o=a.oracle.resolve()
tools=Path(__file__).resolve().parent.parent/'alpha11-60s'/'bench-code'
files=dict(candidate=c/'rvl-preview',candidate_core=c/'rvl-preview-core',candidate_index=c/'rvl-preview-index',
           native=old/'rvl-preview',core=old/'rvl-preview-core',index=old/'rvl-preview-index',
           ffmpeg=a.ffmpeg,fixture=a.fixture,comparator=tools/'ffmpeg-dense-reference.py',manifest=o/'manifest.json',
           oracle_pixels=o/'out.1080',oracle_low=o/'out.540')
q=json.loads(a.identities.read_text())
def verify(loc,expected):
    loc=loc.resolve()
    with loc.open('rb') as f: got=hashlib.file_digest(f,'sha256').hexdigest()
    if got!=expected: raise SystemExit(f'Input differs from the recorded evidence: {loc.name}')
    return str(loc)
for name,loc in files.items():
    q[name]['path']=verify(loc,q[name]['sha256'])
q['helper_sha']={verify(tools/name,digest):digest for name,digest in q['helper_sha'].items()}
with a.output.open('x') as out:
    json.dump(q,out,indent=2)
    out.write('\n')
