#!/usr/bin/env python3
"""Parallel FFmpeg strategies only, no candidate code or candidate timing."""
from pathlib import Path
from statistics import median
import hashlib,json,os,shutil,subprocess,sys,time
root=Path(sys.argv[1]);ff,fixture=sys.argv[2:]
oracle=root/'oracle'
m=json.loads((oracle/'manifest.json').read_text())
expected_pts=dict(time_base=m['time_base'],pts=[v['pts'] for v in m['selected']])
def h(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
expected={f:h(oracle/f) for f in ('out.1080','out.540')}
lanes=('group22','stream42','group41','stream31')
sample={k:[] for k in lanes};bad=set()
assert sorted(os.sched_getaffinity(0))==[2,3,4,5]
for round,order in enumerate((lanes[2:]+lanes[:2],lanes,lanes[::-1])):
    for n in order:
        out=root/f'screen-{round}-{n}'
        with (root/f'{out.name}.log').open('xb') as log:
            t=time.monotonic_ns()
            x=subprocess.run([sys.executable,'-B','ffmpeg-dense-reference.py','--ffmpeg',ff,
                              '--input',fixture,'--output',str(out),'--lane',n],stdout=log,stderr=log)
            s=(time.monotonic_ns()-t)/1e9
        valid=x.returncode==0 and {v.name for v in out.iterdir()}=={'out.1080','out.540','pts.json'} \
              and all(h(out/f)==want for f,want in expected.items()) \
              and json.loads((out/'pts.json').read_text())==expected_pts
        row=dict(round=round,lane=n,seconds=s,ok=valid,code=x.returncode)
        with (root/'comparator-screen.jsonl').open('a') as f:print(json.dumps(row),file=f,flush=True)
        if valid:
           if round:sample[n].append(s)
           shutil.rmtree(out)
        else:bad.add(n)
med={n:median(s) for n,s in sample.items() if n not in bad and len(s)==2}
assert len(med)>=2,med
out=dict(timing_median_s=med,failed_sorted=sorted(bad),lanes=sorted(med,key=med.get)[:2])
(root/'comparator-screen-selection.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
