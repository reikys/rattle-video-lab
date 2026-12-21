#!/usr/bin/env python3
"""Preselected single 1080p output on 60s SDO, not the dual-output benchmark."""
from fractions import Fraction
from pathlib import Path
import hashlib,itertools,json,os,random,shutil,statistics,subprocess,sys,time
base,ff,ref,video,raw,p=map(Path,sys.argv[1:7]);lspath=sys.argv[7]
identity=base.parent.parent/'SHA256SUMS'
known=[json.loads(x) for x in raw.read_text().splitlines()]
ref_pts=known[0]['pts']; digest=known[0]['output_sha256']['out.1080']
assert len(known)==39 and all(x['pts']==ref_pts and x['output_sha256']['out.1080']==digest for x in known)
assert len(ref_pts['pts'])==32
def sha(q):
 with q.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(video)=='001606c6dd937ffb0622d85bf7ba1598f9de22bcb728d4313735b3191625d43e'
assert sha(base)=='5e61a3b123422c5e866a8503f579718a395051e173bdeb675413bc336ef8722b'
assert list(sorted(os.sched_getaffinity(0)))==[2,3,4,5]
flags=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames,time_base,chroma_location','-of','json',str(video)]))
assert flags['streams']==[dict(chroma_location='center',time_base='1/12288',nb_frames='1440')]
env=os.environ|{'LD_LIBRARY_PATH':lspath,'LC_ALL':'C'}
available=subprocess.check_output([str(ff),'-filters'],env=env,text=True)
if not any(len(l.split())>=2 and l.split()[1]=='select' for l in available.splitlines()):
    raise SystemExit('The pinned reference needs the select filter; see REPRODUCE.md')
v=subprocess.check_output([str(ff),'-version'],env=env,text=True)
pin=Path(sys.argv[8])
assert sha(pin)=='4ae3618b0d38a14bb8f86a6b90de63c4b6b55d4de8e812a4900d07d2188b54de'
assert v.startswith('ffmpeg version 9.1') and '--disable-x86asm' not in v
finger=dict(ffmpeg_sha=sha(ff),candidate_sha=sha(base),fixture_sha=sha(video),reference_rows_sha=sha(raw),
            version=v,ffmpeg_source_sha=sha(pin),source_scripts={z.name:sha(z) for z in ref.parent.glob('*.py')},expected_output=digest,pts=ref_pts)
(p/'freeze.json').write_text(json.dumps(finger,indent=2)+'\n')
times=','.join(f'{r.numerator}/{r.denominator}' for i in range(32) if (r:=Fraction(1,4)+i*Fraction(37,20)))
def trial(key,lane):
 out=p/f'{key}-{lane}'
 if lane=='rattle':
    argv=[str(base),'--input',str(video),'--times',times,'--output-dir',str(out),'--chroma','center','--parallel','4','--outputs','1080','--decode-mode','cfr24']
 else:argv=[sys.executable,'-B',str(ref),'--ffmpeg',str(ff),'--input',str(video),'--output',str(out),'--lane',lane]
 with open(str(out)+'.stdout','wb') as f,open(str(out)+'.stderr','wb') as e:
    t=time.monotonic_ns()
    proc=subprocess.Popen(argv,env=(env if lane!='rattle' else os.environ),stdout=f,stderr=e)
    _,status,ru=os.wait4(proc.pid,0);t=time.monotonic_ns()-t;proc.returncode=os.waitstatus_to_exitcode(status)
 assert proc.returncode==0,(lane,proc.returncode)
 assert sorted(z.name for z in out.iterdir())==['out.1080','pts.json']
 assert sha(out/'out.1080')==digest and json.loads((out/'pts.json').read_text())==ref_pts
 if lane=='rattle':assert json.loads(Path(str(out)+'.stdout').read_text())['decode_route']=='cfr24'
 shutil.rmtree(out)
 q=dict(key=key,lane=lane,wall_ns=t,cpu_s=ru.ru_utime+ru.ru_stime,max_child_rss_kib=ru.ru_maxrss)
 with (p/'runs.jsonl').open('a') as f:print(json.dumps(q),file=f,flush=True)
 return q
candidates=['stream42','stream31','group22','group41']
scan={k:[] for k in candidates}
for i in range(3):
 for c in candidates[i:]+candidates[:i]:scan[c].append(trial(f'screen-{i}',c)['wall_ns']/1e9)
controls=sorted(candidates,key=lambda c:statistics.median(scan[c]))[:2]
(p/'screen.json').write_text(json.dumps(dict(medians_s={k:statistics.median(v) for k,v in scan.items()},eligible=controls),indent=2)+'\n')
print('frozen finalists',controls,flush=True)
lanes=['rattle']+controls
for u in lanes:trial('warmup',u)
order=list(itertools.permutations(lanes))*2
rng=random.Random(122034);rng.shuffle(order)
actual={u:{} for u in lanes}
for i,v in enumerate(order):
 for u in v:actual[u][i]=trial(i,u)['wall_ns']/1e9
def p95(a):
 q=sorted(a);v=(len(q)-1)*.95;i=int(v);return q[i]+(v-i)*(q[min(i+1,len(q)-1)]-q[i])
paired={}
for u in controls:
 qs=[actual[u][i]/actual['rattle'][i] for i in range(12)]
 bs=sorted(statistics.median(rng.choices(qs,k=12)) for _ in range(20000))
 paired[u]=dict(ratio=statistics.median(qs),ci95=[bs[500],bs[19499]])
best=min(controls,key=lambda u:paired[u]['ratio'])
out=dict(scope='Only exact CFR24 1080p SDO benchmark 32 times 4 CPUs',speed_controls=controls,conservative=best,
         confirmed_exact=True,paired=paired,medians_s={u:statistics.median(actual[u].values()) for u in lanes},
         p95_s={u:p95(actual[u].values()) for u in lanes},
         gate=paired[best]['ratio']>=1.2 and paired[best]['ci95'][0]>1 and p95(actual['rattle'].values())<=p95(actual[best].values()))
(p/'summary.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
