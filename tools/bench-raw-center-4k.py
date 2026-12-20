#!/usr/bin/env python3
"""Reproduce 24 single-CPU read/write pairs using pre-normalized raw data."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import statistics as st
import subprocess as sp
import tempfile
import time

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input',type=Path,required=True,help='24 packed 3840×2160 CENTER I420 frames')
parser.add_argument('--ffmpeg',type=Path,required=True,help='Pinned optimized FFmpeg executable')
parser.add_argument('--launcher',type=Path,required=True,help='Standalone alpha.4 launcher')
parser.add_argument('--work-dir',type=Path,required=True,help='Empty work directory on measured filesystem')
parser.add_argument('--cpu',type=int,required=True,help='Single Linux logical CPU to pin')
p=parser.parse_args()
input_path=p.input.resolve(strict=True)
launcher=p.launcher.resolve(strict=True)
ffmpeg=p.ffmpeg.resolve(strict=True)
assert input_path.stat().st_size==298598400 and p.work_dir.is_dir()
os.sched_setaffinity(0,{p.cpu})
with input_path.open('rb') as f:
    while f.read(1<<22):
        pass
filter0='scale=1920:1080:flags=area:in_chroma_loc=center:out_chroma_loc=center'
rng=random.Random(1220)
gold=None
with tempfile.TemporaryDirectory(dir=p.work_dir) as work:
    dst=Path(work)/'out.i420'
    def run(lane,phase,rep,slot):
        global gold
        if lane=='R':
            cmd=[str(launcher),'--input',str(input_path),'--output',str(dst),'--width','3840','--height','2160','--box2-center','--json']
        else:
            vf=filter0+(':threads=1' if lane=='F1' else '')
            cmd=[str(ffmpeg),'-nostdin','-hide_banner','-loglevel','error','-n','-f','rawvideo','-pixel_format','yuv420p','-video_size','3840x2160','-i',str(input_path),'-map','0:v:0','-an','-sn','-dn','-vf',vf,'-pix_fmt','yuv420p','-threads:v','1','-c:v','rawvideo','-f','rawvideo',str(dst)]
        start=time.perf_counter_ns()
        x=sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.PIPE)
        _,status,ru=os.wait4(x.pid,0)
        secs=time.perf_counter_ns()-start
        x.returncode=os.waitstatus_to_exitcode(status)
        stdout,stderr=x.communicate()
        if x.returncode or stderr or dst.stat().st_size!=74649600:
            raise RuntimeError(f'{lane}: {x.returncode}, {stderr!r}')
        if lane=='R':
            report=json.loads(stdout)
            if (report['status'],report['frames'],report['error'])!=('ok',24,None):
                raise RuntimeError(f'Unexpected report: {report}')
        with dst.open('rb') as f:
            digest=hashlib.file_digest(f,'sha256').hexdigest()
        if gold is None:
            gold=digest
        if digest!=gold:
            raise RuntimeError(f'Byte parity failed for {lane}')
        dst.unlink()
        print(json.dumps({'lane':lane,'phase':phase,'rep':rep,'slot':slot,'ns':secs,
                          'cpu_s':ru.ru_utime+ru.ru_stime,'rss_kib':ru.ru_maxrss,'output_sha256':digest}),flush=True)
        return secs
    for i,v in enumerate(('R','F0','F1')):
        run(v,'warm',i,0)
    pilot={v:[] for v in ('F0','F1')}
    starts=['F0','F1']*3
    rng.shuffle(starts)
    for i,v in enumerate(starts):
        for j,k in enumerate((v,'F1' if v=='F0' else 'F0')):
            pilot[k].append(run(k,'pilot',i,j))
    win=min(pilot,key=lambda v:st.median(pilot[v]))
    starts=['R',win]*12
    rng.shuffle(starts)
    pairs={'R':[],win:[]}
    for i,v in enumerate(starts):
        times={k:run(k,'pair',i,j) for j,k in enumerate((v,win if v=='R' else 'R'))}
        pairs[v].append(times[win]/times['R'])
    values=list(pairs['R'])+list(pairs[win])
    bootstrap=sorted(st.median([x for g in pairs.values() for x in rng.choices(g,k=len(g))])
                     for _ in range(10000))
    print(json.dumps({'baseline':win,'pairs':24,'paired_median_speed':st.median(values),
                      'paired_95pct':[bootstrap[250],bootstrap[9749]]}))
