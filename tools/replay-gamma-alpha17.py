"""Reproduce the exact alpha.17 comparison and safety controls."""
import ctypes,hashlib,json,math,os,random,resource,statistics,subprocess as sp,sys,tempfile,time
from pathlib import Path
import argparse
parser=argparse.ArgumentParser(description="Replay the matched raw gamma file-to-two-files job.")
parser.add_argument("ffmpeg",type=Path)
parser.add_argument("candidate",type=Path,help="alpha.17 launcher with both workers")
parser.add_argument("fixtures",type=Path,help="directory with the three frozen input files")
parser.add_argument("output_root",type=Path,help="existing trusted local output directory")
parser.add_argument("--check-only",action="store_true",help="Verify all lanes without recording a timed comparison")
args=parser.parse_args()
root=args.output_root.resolve()
ff=args.ffmpeg.resolve()
candidate=args.candidate.resolve()
worker=candidate.with_name('rvl-pyramid-nv12-gamma08-core')
assert len(os.sched_getaffinity(0))==4, 'Pin this command to four logical CPUs'
env={'PATH':'/usr/bin:/bin','LC_ALL':'C'}
if 'LD_LIBRARY_PATH' in os.environ: env['LD_LIBRARY_PATH']=os.environ['LD_LIBRARY_PATH']
inputs={'cloud':'7fc9f493dda297adfd293d73cc1d292c5077122fe97df9ee081643de90c9a928','florian':'44209ed4f2b8784444cd823ab94c5d6530bdc6c54b0994f33ccbbd30a93306b4','rhine-aerial':'a8fc9f1d1df59cbcab219b2150704fed76d924b434720b0903393577050c24cc'}
sizes=(1920*1080,960*540); frames=12
oracle_table=bytes(math.floor(255*((i/255)**0.8)+0.5) for i in range(256))
opts={'ff11':(1,1),'ff22':(2,2),'ff41':(4,1),'ff44':(4,4)}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(worker)=='e9af952b091405d21c892e3e040852e3026c5cd4096c78b662493ad02e6deea0'
assert sha(candidate)=='eaf8ed8a4cd48e2feb54c39660e723b2774b9b65c84051f0b1bd10787d628b67'
assert sha(candidate.with_name('rvl-pyramid-nv12-core'))=='face10ddca9999fd20a3a29185e6bb93105dcd4438481e1a7051bd6c4b9f9094'
assert b'lutyuv' in sp.check_output([ff,'-hide_banner','-filters'],env=env)
if sha(ff) != '6f7ece3984b763c83c80dd3001f36c84624f2b611e886fbec3ee1c4e70244f40':
 print('Different FFmpeg executable: record its build and SIMD settings; this is a new replication.',flush=True)
def source(k):return args.fixtures.resolve()/f'{k}.center.i420'
for k,v in inputs.items():assert sha(source(k))==v
d=Path(tempfile.mkdtemp(prefix='gamma-product-formal-',dir=root));print(d.name,flush=True)
ss='floor(255*pow(val/255,0.8)+0.5)'
def graph(scale_threads,gamma):
 scale='flags=area:threads='+str(scale_threads)+':in_chroma_loc=center:out_chroma_loc=center'
 g="lutyuv=y='"+ss+"':u=val:v=val," if gamma else ''
 return f'[0:v]scale=1920:1080:{scale},format=yuv420p,split=2[hi0][lo0];[hi0]{g}format=nv12[hi];[lo0]scale=960:540:{scale},format=yuv420p,{g}format=nv12[lo]'
def sync_dir(p):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
 try:os.fsync(fd)
 finally:os.close(fd)
def measured(cmd,env):
 with tempfile.TemporaryFile(dir=d) as outs, tempfile.TemporaryFile(dir=d) as errs:
  p=sp.Popen(cmd,env=env,stdout=outs,stderr=errs)
  _,status,detail=os.wait4(p.pid,0)
  p.returncode=os.waitstatus_to_exitcode(status)
  outs.seek(0);errs.seek(0);out=outs.read();err=errs.read()
  if p.returncode:raise sp.CalledProcessError(p.returncode,cmd,out,err)
  return out,detail.ru_maxrss
def ffmpeg(k,loc,key,gamma=True):
 sw,flt=opts[key]
 cmd=[ff,'-nostdin','-n','-hide_banner','-loglevel','error','-f','rawvideo','-pixel_format','yuv420p','-video_size','3840x2160','-chroma_sample_location','center','-i',source(k),'-filter_complex_threads',str(flt),'-filter_complex',graph(sw,gamma)]
 for tag,file in [('hi','half-1920x1080.nv12'),('lo','quarter-960x540.nv12')]:
  cmd+=['-map','['+tag+']','-c:v','rawvideo','-threads:v','1','-f','rawvideo',loc/file]
 return measured(cmd,env)
names=('half-1920x1080.nv12','quarter-960x540.nv12')
expected={}
for k in inputs:
 p=d/f'oracle-{k}';p.mkdir()
 ffmpeg(k,p,'ff11',False)
 out=[]
 for name,n in zip(names,sizes):
  data=(p/name).read_bytes();assert len(data)==frames*n*3//2
  q=hashlib.sha256()
  for i in range(0,len(data),n*3//2):
   q.update(data[i:i+n].translate(oracle_table))
   q.update(data[i+n:i+n*3//2])
  out.append(q.hexdigest());(p/name).unlink()
 p.rmdir();expected[k]=out
(d/'freeze.json').write_text(json.dumps({'inputs':inputs,'expected':expected,'ffmpeg_sha':sha(ff),'launcher_sha':sha(candidate),'worker_sha':sha(worker),'opts':opts,'graph':graph(4,True),'frames':frames},indent=2)+'\n')
scopes=('rattle','ff41','ff44','ff11')
# Advance with the union of the two fastest screening graphs per clip, frozen.
r=random.Random(12220132)
orders=[]
for _ in range(5):
 x=list(scopes);r.shuffle(x)
 block=[x[i:]+x[:i] for i in range(len(x))];r.shuffle(block);orders.extend(block)
(d/'schedule.json').write_text(json.dumps({'orders':orders,'selection':'union of per-clip two fastest screening medians','compare':'lowest median paired speed for each clip, 30000 percentile bootstrap resamples'},indent=2)+'\n')
def trial(k,lane,num):
 p=d/f'trial-{k}-{lane}-{num}';p.mkdir()
 out=p/'out';st=p/'stage'
 usage=resource.getrusage(resource.RUSAGE_CHILDREN);start=time.monotonic_ns()
 if lane=='rattle':
  rr,rss=measured([candidate,'--input',source(k),'--output-dir',out,'--chroma-center','--luma-gamma-08','--json'],{'PATH':'/usr/bin:/bin','LC_ALL':'C'})
 else:
  st.mkdir()
  try:_,rss=ffmpeg(k,st,lane)
  except sp.CalledProcessError as e: print(e.stderr.decode(errors='replace'),flush=True);raise
  for name in names:
   with (st/name).open('rb') as f:os.fsync(f.fileno())
  sync_dir(st)
  libc=ctypes.CDLL(None,use_errno=True)
  if libc.renameat2(-100,os.fsencode(st),-100,os.fsencode(out),1):raise OSError(ctypes.get_errno(),'renameat2')
  sync_dir(p)
 wall=(time.monotonic_ns()-start)/1e9
 after=resource.getrusage(resource.RUSAGE_CHILDREN)
 cpu=after.ru_utime+after.ru_stime-usage.ru_utime-usage.ru_stime
 if lane=='rattle':
  report=json.loads(rr);assert report['status']=='ok' and report['output_committed'] and report['frames']==frames and report['luma_curve']=='gamma08'
 osizes=[(out/name).stat().st_size for name in names];assert osizes==[frames*n*3//2 for n in sizes]
 actual=[sha(out/name) for name in names]
 assert actual==expected[k],(k,lane,'gamma output mismatch',actual,expected[k])
 for name in names:(out/name).unlink()
 out.rmdir();p.rmdir()
 row={'clip':k,'lane':lane,'block':num,'wall_s':wall,'cpu_s':cpu,'peak_rss_kib':rss,'exact_output_frames':2*frames}
 with (d/'runs.jsonl').open('a') as sink:print(json.dumps(row),file=sink)
 print(json.dumps(row),flush=True)
 return row
if args.check_only:
 for k in inputs:
  for lane in scopes:trial(k,lane,'check')
 print('Exact output and frame counts verified in every lane; no timing comparison.')
 sys.exit(0)
report={}
def p95(v):
 values=sorted(v);i=(len(values)-1)*0.95;j=int(i);return values[j]+(i-j)*(values[j+1]-values[j])
for k in inputs:
 for lane in scopes:trial(k,lane,'warm')
 blocks=[{l:trial(k,l,i) for l in order} for i,order in enumerate(orders)]
 med=statistics.median
 refs={}
 for l in scopes[1:]:
  paired=[row[l]['wall_s']/row['rattle']['wall_s'] for row in blocks]
  ci=sorted(med(r.choices(paired,k=len(paired))) for _ in range(30000))
  refs[l]={'speed':med(paired),'ci95':[ci[750],ci[29249]],'paired':paired}
 key=min(refs,key=lambda k:refs[k]['speed'])
 stats={l:{'median_s':med(x[l]['wall_s'] for x in blocks),'p95_s':p95([x[l]['wall_s'] for x in blocks]),'cpu_median_s':med(x[l]['cpu_s'] for x in blocks),'median_peak_rss_kib':med(x[l]['peak_rss_kib'] for x in blocks)} for l in scopes}
 report[k]={'conservative':key,'corners':refs,'stats':stats,'exact':2*frames*len(scopes)*len(blocks)}
(d/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
