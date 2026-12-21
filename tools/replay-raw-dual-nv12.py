"""Matched vectorized FFmpeg CLI versus fused Rattle raw 4K CENTER -> dual NV12."""
import ctypes,hashlib,json,os,random,resource,statistics,subprocess as sp,tempfile,time
from pathlib import Path
import argparse
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("ffmpeg", type=Path, help="FFmpeg 9.1 executable")
parser.add_argument("launcher", type=Path, help="alpha.16 packaged launcher")
parser.add_argument("fixtures", type=Path, help="directory containing the two named CENTER fixtures")
parser.add_argument("output_root", type=Path, help="existing trusted local work directory")
args = parser.parse_args()
FF, APP = args.ffmpeg.resolve(), args.launcher.resolve()
ENGINE = APP.with_name("rvl-pyramid-nv12-core")
F = args.fixtures.resolve()
D = args.output_root.resolve()
ENV = os.environ.copy()
print("FFmpeg SHA-256:", hashlib.file_digest(FF.open("rb"), "sha256").hexdigest(), flush=True)
def sha(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
if sha(FF) != "128de48ec204ea199e411bb6dd8509bc5038d02b8a2ad76f8a5761daa468657a":
 print("Different FFmpeg binary from the original test. Treat as a new replication.",flush=True)
assert sha(ENGINE)=='face10ddca9999fd20a3a29185e6bb93105dcd4438481e1a7051bd6c4b9f9094'
assert sha(APP)=='3bb98fe501813ca56d20427878b2fb217452bdc3ba148d693d671aacdee35f14'
inputs={'cloud':'156a3d870e2772ec680e7110a12c0c36d28aa663b76f448c38e8dfbaf23bfc12','florian':'03ddbf38d01dc5581d1e9d77ad1378ab16c148ac4c9e4cd2802cca8f72f02348'}
for k,v in inputs.items():assert sha(F/f'{k}.center.i420')==v
assert len(os.sched_getaffinity(0))==4, 'Pin this command to exactly four logical CPUs'
d=Path(tempfile.mkdtemp(prefix='alpha16-formal-',dir=D));print(d.name,flush=True)
settings={'ff11':(1,1),'ff22':(2,2),'ff44':(4,4),'ff41':(4,1)}
rng=random.Random(12220110)
names=['rattle','ff41','ff44']
schedule=[]
for _ in range(4):
 base=[*names];rng.shuffle(base)
 rotations=[base[i:]+base[:i] for i in range(3)];rng.shuffle(rotations);schedule.extend(rotations)
(d/'freeze.json').write_text(json.dumps(dict(inputs=inputs,frame_count=12,launcher_sha=sha(APP),engine_sha=sha(ENGINE),scope='packed 4K CENTER I420 file to exact paired 1080p and cascaded 540p NV12 files, one input, durable paired publication; no compressed video or general transcoding',screen=False,schedule=schedule,settings=settings,selected=['ff41','ff44'],gates={'both median speedup at least':1.20,'both interval lower greater than':1.0}),indent=2)+'\n')
def execute(cmd,**kwargs):
 p=sp.Popen(cmd,**kwargs)
 try:
  _,status,r=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(status)
  assert p.returncode==0,p.returncode
  return r.ru_maxrss
 finally:
  if p.returncode is None:p.kill();p.wait()
def graph(threads):
 v=f'flags=area:threads={threads}:in_chroma_loc=center:out_chroma_loc=center'
 return f'[0:v]scale=1920:1080:{v},format=yuv420p,split=2[h0][t];[h0]format=nv12[h];[t]scale=960:540:{v},format=yuv420p,format=nv12[l]'
def ff(src,hi,lo,lane):
 sw,flt=settings[lane]
 return execute([FF,'-nostdin','-hide_banner','-loglevel','error','-f','rawvideo','-pixel_format','yuv420p','-video_size','3840x2160','-chroma_sample_location','center','-i',src,'-filter_complex_threads',str(flt),'-filter_complex',graph(sw),'-map','[h]','-c:v','rawvideo','-threads:v','1','-f','rawvideo',hi,'-map','[l]','-c:v','rawvideo','-threads:v','1','-f','rawvideo',lo],env=ENV)
def syncdir(p):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
def sizes(a,b):return a.stat().st_size==12*3110400 and b.stat().st_size==12*777600
oracle={}
for k in inputs:
 p=d/f'oracle-{k}';p.mkdir()
 hi,lo=p/'hi.nv12',p/'lo.nv12'
 ff(F/f'{k}.center.i420',hi,lo,'ff11')
 assert sizes(hi,lo)
 oracle[k]=[sha(hi),sha(lo)]
 hi.unlink();lo.unlink()
(d/'oracle.json').write_text(json.dumps(oracle,indent=2)+'\n')
def trial(k,block,lane):
 src=F/f'{k}.center.i420'
 p=d/f'{k}-{block}-{lane}';p.mkdir()
 before=resource.getrusage(resource.RUSAGE_CHILDREN);start=time.monotonic_ns()
 stage=p/'stage'
 final=p/'output'
 if lane=='rattle':
  cmd=[APP,'--input',src,'--output-dir',final,'--chroma-center','--json']
  rp=p/'report.json'
  with rp.open('xb') as stream:rss=execute(cmd,stdout=stream)
 else:
  stage.mkdir()
  hi,lo=stage/'hi.nv12',stage/'lo.nv12'
  rss=ff(src,hi,lo,lane)
  for f in (hi,lo):
   with f.open('rb') as h:os.fsync(h.fileno())
  syncdir(stage)
  if ctypes.CDLL(None,use_errno=True).renameat2(-100,os.fsencode(stage),-100,os.fsencode(final),1):raise OSError(ctypes.get_errno(),'pair promotion')
  syncdir(p)
 end=time.monotonic_ns();after=resource.getrusage(resource.RUSAGE_CHILDREN)
 if lane=='rattle':
  j=json.loads(rp.read_text());assert j['status']=='ok' and j['output_committed'] and j['frames']==12
  hi,lo=final/'half-1920x1080.nv12',final/'quarter-960x540.nv12'
 else:hi,lo=final/'hi.nv12',final/'lo.nv12'
 assert sizes(hi,lo) and [sha(hi),sha(lo)]==oracle[k],(k,lane)
 hi.unlink();lo.unlink()
 row=dict(clip=k,block=block,lane=lane,wall=(end-start)/1e9,cpu=after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime,exact=24,peak_rss_kib=rss)
 with (d/'runs.jsonl').open('a') as f:print(json.dumps(row),file=f,flush=True);os.fsync(f.fileno())
 print(row,flush=True)
 return row
out={}
m=statistics.median
def p95(q):
 q=sorted(q);i=(len(q)-1)*.95;j=int(i);return q[j]+(q[j+1]-q[j])*(i-j)
for k in inputs:
 for lane in schedule[0]:trial(k,'warm',lane)
 r=[{lane:trial(k,i,lane) for lane in order} for i,order in enumerate(schedule)]
 result={}
 for lane in ('ff41','ff44'):
  ratios=[v[lane]['wall']/v['rattle']['wall'] for v in r]
  bs=sorted(m(rng.choices(ratios,k=12)) for _ in range(30000))
  result[lane]={'speedup':m(ratios),'ci95':[bs[750],bs[29249]],'raw':ratios}
 control=min(result,key=lambda k:result[k]['speedup'])
 out[k]=dict(conservative=control,matched=result,lanes={lane:dict(median_s=m([v[lane]['wall'] for v in r]),p95_s=p95([v[lane]['wall'] for v in r]),cpu_s=m([v[lane]['cpu'] for v in r]),rss_kib=m([v[lane]['peak_rss_kib'] for v in r])) for lane in names},exact=36*24,gate=result[control]['speedup']>=1.20 and result[control]['ci95'][0]>1)
(d/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
print(out,flush=True)
