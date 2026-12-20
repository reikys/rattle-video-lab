"""Exact guarded-package vs frozen CLI equivalent publication work."""
from pathlib import Path
import argparse,json,os,subprocess as sp,sys
from targets import REQUESTS_REAL

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('lane','input','output','ffmpeg','ffprobe','package'):p.add_argument('--'+k,required=True)
    for k in ('decoders','sws','graph'):p.add_argument('--'+k,required=True)
    a=p.parse_args()
    r=Path(a.output); origin=Path(__file__).resolve().parent
    if a.lane=='guarded':
        request=','.join(f'{q.numerator}/{q.denominator}' for q in REQUESTS_REAL)
        x=sp.run([a.package,'--input',a.input,'--times',request,'--output-dir',a.output],
            stdout=sp.PIPE,check=True)
        assert json.loads(x.stdout)=={'ok':True,'frames':7,'files':['out.1080','out.540','pts.json']}
    else:
        stage=r.with_name(r.name+'.stage')
        sp.run([sys.executable,'-B',str(origin/'run-request-lane.py'),
            '--input',a.input,'--output',str(stage),'--ffmpeg',a.ffmpeg,'--ffprobe',a.ffprobe,
            '--rattle','/unused','--lane',a.lane,'--decoders',a.decoders,'--sws',a.sws,'--graph',a.graph,
            *map(str,REQUESTS_REAL)],check=True)
        for n in ('out.1080','out.540','pts.json'):
            with (stage/n).open('rb') as f:os.fsync(f.fileno())
        fd=os.open(stage,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
        # The package uses no-clobber on the user-facing directory. The
        # benchmark has a trusted exclusive staging root and unique names.
        assert not os.path.lexists(r)
        os.rename(stage,r)
