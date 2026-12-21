#!/usr/bin/env python3
"""Replay matched pinned FFmpeg, optimized C, and native Rattle file-to-file timings."""
import argparse, sys, ctypes, fcntl, hashlib, json, math, os, random, statistics, subprocess, tempfile, time
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
for v in ('ffmpeg-build','package','controls','fixture','fixture-manifest','work','qualification'):
    p.add_argument('--'+v,required=True,type=Path)
p.add_argument('--mode',choices=('qualify','warm','cold'),required=True)
p.add_argument('--runtime-lib-dir',type=Path,action='append',default=[])
a=p.parse_args()
f=a.ffmpeg_build.resolve(strict=True)
ff=f/'ffmpeg'; cli=a.package.resolve(strict=True)/'bin/rattle-pyramid-nv12'
controls=a.controls.resolve(strict=True)
env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LD_LIBRARY_PATH':':'.join(str(x) for x in [*sorted(f.glob('lib*')),*a.runtime_lib_dir] if x.is_dir())}
libc=ctypes.CDLL(None,use_errno=True)
assert len(os.sched_getaffinity(0))==4
assert 'ffmpeg version 9.1' in subprocess.check_output([ff,'-version'],env=env,text=True)
assert 'HAVE_X86ASM=yes' in (f/'ffbuild/config.mak').read_text()
assert subprocess.check_output([cli,'--version'],env=env,text=True).strip().endswith('v0.1.0-alpha.21')
names=('half-1920x1080.nv12',)
src=a.fixture.resolve(strict=True)
m=json.loads(a.fixture_manifest.read_text())
assert m['frames']==72 and m['source_meta']['chroma_location']=='left' and m['strides']==[4096,2048,2048]
with src.open('rb') as h:
    assert hashlib.file_digest(h,'sha256').hexdigest()==m['padded']
    os.fsync(h.fileno())
fixtures={'holdout':(src,m)}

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

libc.mmap.argtypes=[ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
libc.mmap.restype=ctypes.c_void_p
libc.mincore.argtypes=[ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_ubyte)]
libc.munmap.argtypes=[ctypes.c_void_p, ctypes.c_size_t]

def evict_and_verify(path):
    with path.open('rb') as src:
        n=os.fstat(src.fileno()).st_size
        pages=(n+os.sysconf('SC_PAGE_SIZE')-1)//os.sysconf('SC_PAGE_SIZE')
        marks=(ctypes.c_ubyte*pages)()
        os.posix_fadvise(src.fileno(),0,n,os.POSIX_FADV_DONTNEED)
        pos=libc.mmap(None,n,0,1,src.fileno(),0)
        if pos==ctypes.c_void_p(-1).value: raise OSError(ctypes.get_errno(),'mmap')
        try:
            if libc.mincore(pos,n,marks): raise OSError(ctypes.get_errno(),'mincore')
            resident=sum(x&1 for x in marks)
        finally:
            if libc.munmap(pos,n): raise OSError(ctypes.get_errno(),'munmap')
        assert resident*1000<=pages,(path.name,resident,pages)
        return resident,pages

def one(clip,lane,block,work,cold,record=True):
    src,m=fixtures[clip]
    with tempfile.TemporaryDirectory(dir=work) as temp, tempfile.TemporaryFile(dir=work) as stderr,tempfile.TemporaryFile(dir=work) as stdout:
        parent=Path(temp); stage=parent/'stage'; out=parent/'out'
        residency=evict_and_verify(src)[0] if cold else None
        start=time.monotonic_ns()
        if lane=='rattle':
            cmd=[cli,'--input',src,'--output-dir',out,'--chroma-left','--padded-i420','--half-only','--json']
            usage=reap([spawn(cmd,[(stdout.fileno(),1),(stderr.fileno(),2)],env)],stderr)
            end=time.monotonic_ns()
            stdout.seek(0); report=json.load(stdout)
            assert report['frames']==72 and report['quarter'] is None and report['status']=='ok' and report['output_committed'] is True and report['workers']==4
        elif lane.startswith('ff'):
            stage.mkdir()
            threads=int(lane[-1]); target=stage/names[0]
            graph=f'scale=1920:1080:flags=area:threads={threads}:in_chroma_loc=left:out_chroma_loc=left,format=yuv420p,format=nv12'
            if lane.startswith('ffnv'):
                graph=graph.removesuffix(',format=yuv420p,format=nv12')+',format=nv12'
            cmd=[ff,'-v','error','-nostdin','-n','-f','rawvideo','-pixel_format','yuv420p','-video_size','3840x2160',
                 '-framerate',m['input_rate'],'-stride','4096,2048,2048','-threads:v','1','-chroma_sample_location','left','-i',src,
                 '-filter_threads',str(threads),'-vf',graph,'-an','-fps_mode','passthrough','-c:v','rawvideo','-threads:v','1','-f','rawvideo',target]
            usage=reap([spawn(cmd,[(stderr.fileno(),2)],env)],stderr)
            durable(stage,out);end=time.monotonic_ns()
        else:
            stage.mkdir()
            kind,parts,threads=lane[:-2],int(lane[-2]),int(lane[-1]); cmd=controls/('one-sws-'+kind)
            with src.open('rb') as i,(stage/names[0]).open('xb') as o:
                ids=[]
                try:
                    for z in range(parts):
                        ids.append(spawn([cmd,str(threads)],[(i.fileno(),3),(o.fileno(),1),(stderr.fileno(),2)],
                                         env|{'RVL_RAW_FIRST':str(z*72//parts),'RVL_RAW_COUNT':str(72//parts)}))
                finally:
                    usage=reap(ids,stderr)
            durable(stage,out);end=time.monotonic_ns()
        assert sorted(x.name for x in out.iterdir())==list(names)
        target=out/names[0];assert target.stat().st_size==72*3110400
        with target.open('rb') as file: exact=hashlib.file_digest(file,'sha256').hexdigest()==m['expected_outputs'][0]
        if not exact:
            if record: raise RuntimeError((clip,lane,'oracle mismatch'))
            return {'clip':clip,'lane':lane,'exact':False}
        row=dict(clip=clip,lane=lane,block=block,cache=('cold' if cold else 'warm'),exact=True,
                 frames=72,wall_s=(end-start)/1e9,pre_pages=residency,cpu_s=sum(u.ru_utime+u.ru_stime for u in usage),
                 rss_per_child_kib=[u.ru_maxrss for u in usage],major_faults=sum(u.ru_majflt for u in usage))
        if record:
            with (work/'runs.jsonl').open('a') as fp:print(json.dumps(row),file=fp)
        print(json.dumps(row),flush=True)
        return row
def order(lanes,blocks,seed):
    rng=random.Random(seed)
    for _ in range(blocks//2):
        a=list(lanes);rng.shuffle(a)
        yield a;yield a[::-1]
def summary(observations):
    z={}; rng=random.Random(120732)
    for lane in observations[0]:
        a=[o[lane] for o in observations]; w=sorted(k['wall_s'] for k in a)
        z[lane]=dict(wall_s=statistics.median(w),p95_s=w[math.ceil(.95*len(w))-1],fps=72/statistics.median(w),
                     cpu_s=statistics.median(x['cpu_s'] for x in a),peak_child_rss_kib=max(max(x['rss_per_child_kib']) for x in a))
        if lane!='rattle':
            r=[o[lane]['wall_s']/o['rattle']['wall_s'] for o in observations]
            b=sorted(statistics.median(rng.choices(r,k=len(r))) for _ in range(30000))
            z[lane].update(paired_speed=statistics.median(r),ci95=[b[750],b[29249]])
    return z
out=a.work.resolve();out.mkdir(mode=0o700)
suite=a.mode;cold=suite=='cold'
blocks=24
families=('rattle','planar41','directy41','ffp4','purec41')
qpath=a.qualification
if suite=='qualify':
    qualified={}
    for k in fixtures:
        qualified[k]=[j for j in families if one(k,j,'qualification',out,False,False)['exact']]
        assert 'rattle' in qualified[k] and any(j.startswith('ff') for j in qualified[k]) and any(j.startswith('planar') for j in qualified[k])
    qpath.write_text(json.dumps(qualified,indent=2)+'\n')
    print(json.dumps(qualified),flush=True)
    sys.exit(0)
q=json.loads(qpath.read_text()); sums={}
# Keep every exact lane in the full cohorts; exclude only failed precision, never by speed.
for clip in fixtures:
    lanes=q[clip]
    for lane in lanes:one(clip,lane,'stabilize',out,cold)
    x=[{lane:one(clip,lane,i,out,cold) for lane in row} for i,row in enumerate(order(lanes,blocks,1220732))]
    sums[clip]=summary(x)
    (out/(clip+'-summary.json')).write_text(json.dumps(sums[clip],indent=2)+'\n')
(out/'summary.json').write_text(json.dumps(sums,indent=2)+'\n')
