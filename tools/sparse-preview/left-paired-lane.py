"""Private LEFT development candidate vs actual FFmpeg accurate seek control."""
from pathlib import Path
import argparse,json,os,subprocess as sp,sys
from targets import REQUESTS_REAL
p=argparse.ArgumentParser()
for k in ('lane','input','output','ffmpeg','ffprobe','package','decoders','sws','graph'):
    p.add_argument('--'+k,required=True)
a=p.parse_args()
if a.lane=='guarded':
    req=','.join(f'{q.numerator}/{q.denominator}' for q in REQUESTS_REAL)
    x=sp.run([a.package,'--input',a.input,'--times',req,'--chroma','left','--output-dir',a.output],stdout=sp.PIPE,check=True)
    assert json.loads(x.stdout)=={'ok':True,'frames':7,'files':['out.1080','out.540','pts.json']}
else:
    dst=Path(a.output);stage=dst.with_name(dst.name+'.stage')
    sp.run([sys.executable,'-B',str(Path(__file__).resolve().with_name('left-fast-seek.py')),
            '--input',a.input,'--output',str(stage),'--ffmpeg',a.ffmpeg,
            '--dec',a.decoders,'--sw',a.sws,'--graph',a.graph],check=True)
    # Benchmark directories have exclusive owners and unique output names.
    assert not os.path.lexists(dst)
    os.rename(stage,dst)
