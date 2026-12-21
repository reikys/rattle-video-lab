#!/usr/bin/env python3
"""Reproduce exact ordered frame output and matched timings for prepared padded sources."""
import argparse
import ctypes
import fcntl
import hashlib
import json
import math
import os
import random
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()

p=argparse.ArgumentParser(description=__doc__)
for key in ('ffmpeg-build','package','controls','media','manifest','work'):
    p.add_argument('--'+key,type=Path,required=True)
p.add_argument('--clip',action='append',required=True)
p.add_argument('--blocks',type=int,default=12)
p.add_argument('--no-cli',action='store_true')
p.add_argument('--only-cli',action='store_true')
p.add_argument('--check-only',action='store_true')
a=p.parse_args()
assert len(os.sched_getaffinity(0))==4, 'Pin to four logical CPUs before replay'
f=a.ffmpeg_build.resolve(strict=True); pkg=a.package.resolve(strict=True)
cli=pkg/'bin/rattle-pyramid-nv12'; ff=f/'ffmpeg'; controls=a.controls.resolve(strict=True)
env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LD_LIBRARY_PATH':':'.join(str(x) for x in sorted(f.glob('lib*')) if x.is_dir())}
document=json.loads(a.manifest.read_text())
assert len(set(a.clip))==len(a.clip)
assert all(c in document['inputs'] for c in a.clip)
lanes=('ff42',) if a.only_cli else ('rattle','direct_pread41','direct_mmap41','direct_mmap22','direct_mmap14')+(() if a.no_cli else ('ff42',))
assert a.blocks==12 or a.check_only
assert not a.only_cli or a.check_only
assert 'ffmpeg version 9.1' in subprocess.check_output([ff,'-version'],env=env,text=True)
assert 'HAVE_X86ASM=yes' in (f/'ffbuild/config.mak').read_text()
assert subprocess.check_output([cli,'--version'],env=env,text=True).strip().endswith(' v0.1.0-alpha.20')
assert sha(cli)==document['launcher']
assert sha(pkg/'bin/rvl-pyramid-nv12-padded-left-core')==document['worker']
sources={k:a.media.resolve(strict=True)/f'{k}.4096-2048-2048.i420' for k in a.clip}
for k,path in sources.items():
    meta=document['inputs'][k]
    assert meta['strides']==[4096,2048,2048] and meta['frames'] in (72,96)
    assert path.stat().st_size==meta['bytes'] and sha(path)==meta['padded'],k
work=a.work.resolve()
work.mkdir(mode=0o700)
results=work/'runs.jsonl'
names=('half-1920x1080.nv12','quarter-960x540.nv12')
sizes=(1920*1080*3//2,960*540*3//2)
libc=ctypes.CDLL(None,use_errno=True)

def spawn(cmd, remap, opts):
    src=[(fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,30),dst) for fd,dst in remap]
    try:
        return os.posix_spawn(str(cmd[0]),[str(x) for x in cmd],opts,
            file_actions=[(os.POSIX_SPAWN_DUP2,p,q) for p,q in src])
    finally:
        for fd,_ in src: os.close(fd)

def reap(pids,err):
    stats=[]; failed=[]
    for pid in pids:
        _,status,usage=os.wait4(pid,0)
        stats.append(usage)
        code=os.waitstatus_to_exitcode(status)
        if code: failed.append((pid,code))
    if failed:
        err.seek(0)
        raise RuntimeError((failed,err.read(2048).decode('utf-8','replace')))
    return stats

def syncdir(d):
    fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

def durable(d,o):
    for name in names:
        with (d/name).open('rb') as x:os.fsync(x.fileno())
    syncdir(d)
    if libc.renameat2(-100,os.fsencode(d),-100,os.fsencode(o),1):
        raise OSError(ctypes.get_errno(),'renameat2')
    syncdir(o.parent)

def ff_cmd(clip,stage,threads):
    scale='flags=area:threads=4:in_chroma_loc=left:out_chroma_loc=left'
    graph=f'[0:v]scale=1920:1080:{scale},format=yuv420p,split=2[h][q];[h]format=nv12[hi];[q]scale=960:540:{scale},format=yuv420p,format=nv12[lo]'
    rate=document['inputs'][clip].get('input_rate','24')
    cmd=[ff,'-nostdin','-n','-hide_banner','-loglevel','error','-f','rawvideo','-pixel_format','yuv420p','-video_size','3840x2160',
        '-framerate',rate,'-stride','4096,2048,2048','-threads:v','1','-chroma_sample_location','left','-i',sources[clip],'-filter_complex_threads',str(threads),'-filter_complex',graph]
    for name,tag in zip(names,('[hi]','[lo]')):
        cmd+=['-map',tag,'-fps_mode','passthrough','-c:v','rawvideo','-threads:v','1','-f','rawvideo',stage/name]
    return cmd

def one(clip,lane,block):
    frames=document['inputs'][clip]['frames']
    with tempfile.TemporaryDirectory(dir=work) as tmp,tmpfile() as log,tmpfile() as report:
        base=Path(tmp);out=base/'out';stage=base/'stage'
        start=time.monotonic_ns()
        if lane=='rattle':
            cmd=[cli,'--input',sources[clip],'--output-dir',out,'--chroma-left','--padded-i420','--json']
            usage=reap([spawn(cmd,[(report.fileno(),1),(log.fileno(),2)],env)],log)
            end=time.monotonic_ns()
            report.seek(0);j=json.load(report)
            assert j.get('chroma_location')=='left' and j['status']=='ok' and j['output_committed'] and j['frames']==frames and j['workers']==4,j
        else:
            stage.mkdir()
            if lane.startswith('direct_'):
                kind=lane.removeprefix('direct_')[:-2]
                partitions,threads=int(lane[-2]),int(lane[-1]); chunk=frames//partitions
                with sources[clip].open('rb') as src,(stage/names[0]).open('xb') as hi,(stage/names[1]).open('xb') as lo:
                    ids=[];problem=None
                    try:
                        for i in range(partitions):
                            ids.append(spawn([controls/('direct-left' if kind=='mmap' else 'direct-left-pread'),str(threads)],[(src.fileno(),3),(hi.fileno(),1),(lo.fileno(),4),(log.fileno(),2)],
                               env|{'RVL_RAW_FIRST':str(chunk*i),'RVL_RAW_COUNT':str(chunk)}))
                    except (OSError,ValueError) as exc:problem=exc
                    usage=reap(ids,log)
                    if problem:raise problem
            else:
                usage=reap([spawn(ff_cmd(clip,stage,int(lane[-1])),[(log.fileno(),2)],env)],log)
            durable(stage,out);end=time.monotonic_ns()
        actual=[sha(out/n) for n in names]
        assert actual==document['inputs'][clip]['expected_outputs'],(clip,lane,block,actual)
        assert [(out/n).stat().st_size for n in names]==[frames*s for s in sizes]
        row={'clip':clip,'lane':lane,'block':block,'wall_s':(end-start)/1e9,
            'cpu_s':sum(u.ru_utime+u.ru_stime for u in usage),
            'rss_by_process_kib':[u.ru_maxrss for u in usage],
            'major_faults':sum(u.ru_majflt for u in usage),'exact':2*frames}
        with results.open('a') as f:print(json.dumps(row),file=f)
        print(json.dumps(row),flush=True)
        return row

def tmpfile():return tempfile.TemporaryFile(dir=work)
summary={}
for clip in a.clip:
    for w in range(1 if a.check_only else 2):
        for lane in (lanes if w==0 else lanes[::-1]):one(clip,lane,'warm'+str(w))
    if a.check_only:continue
    rng=random.Random(12220317)
    orders=[]
    b=list(lanes);rng.shuffle(b)
    zig=[0]+[item for p in zip(range(1,len(b)//2+1),range(len(b)-1,len(b)//2,-1)) for item in p]
    zig+=(list(range(len(b))) and [i for i in range(len(b)) if i not in zig])
    assert sorted(zig)==list(range(len(b)))
    rotations=[[b[(i+j)%len(b)] for i in zig] for j in range(len(b))]
    rng.shuffle(rotations)
    orders=[laneorder for order in rotations for laneorder in (order, order[::-1])]
    while len(orders)<a.blocks:
        extra=list(b);rng.shuffle(extra);orders.extend((extra,extra[::-1]))
    observations=[{lane:one(clip,lane,i) for lane in order} for i,order in enumerate(orders[:a.blocks])]
    refs={}
    for lane in lanes[1:]:
        paired=[r[lane]['wall_s']/r['rattle']['wall_s'] for r in observations]
        d=sorted(statistics.median(rng.choices(paired,k=len(paired))) for _ in range(30000))
        refs[lane]={'paired_speed':statistics.median(paired),'ci95':[d[750],d[29249]]}
    med={}
    for lane in lanes:
        xs=[r[lane] for r in observations]
        times=sorted(r['wall_s'] for r in xs)
        med[lane]={'median_wall_s':statistics.median(times),'p95_s':times[math.ceil(.95*len(times))-1],
            'cpu_s':statistics.median(r['cpu_s'] for r in xs),'peak_rss_kib':max(max(r['rss_by_process_kib']) for r in xs),
            'fps':document['inputs'][clip]['frames']/statistics.median(times),'stddev_s':statistics.stdev(times)}
    summary[clip]={'refs':refs,'lanes':med}
    (work/f'{clip}-summary.json').write_text(json.dumps(summary[clip],indent=2)+'\n')
(work/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
