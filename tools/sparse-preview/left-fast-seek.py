"""Private optimized FFmpeg control: accurate seek; codec pre-encode PTS."""
import argparse
from decimal import Decimal, localcontext, ROUND_FLOOR
from fractions import Fraction
import json,os
from pathlib import Path
import shutil,subprocess as sp

TASKS=('21/100','11/5','541/100','46/5','59/5','801/50','92/5')
TB=Fraction(1,12288)  # Normalized development fixtures only; checked in preflight.
def as_ffmpeg_seconds(r):
    t=Fraction(r)
    with localcontext() as c:
        c.prec=32
        return str((Decimal(t.numerator)/Decimal(t.denominator)).quantize(Decimal('0.000001'),rounding=ROUND_FLOOR))
def run(ff, src, path, dec, sw, graph):
    path.mkdir(exist_ok=False); parts=path/'parts'; parts.mkdir(); pts=[]
    with (path/'out.1080').open('xb') as a,(path/'out.540').open('xb') as b:
        for t in TASKS:
            lp,spth,stats=(parts/'l',parts/'s',parts/'pts')
            f=f'flags=area:threads={sw}:in_chroma_loc=left:out_chroma_loc=left'
            cmd=[ff,'-nostdin','-hide_banner','-loglevel','error','-n','-copyts','-ss',as_ffmpeg_seconds(t),
                 '-accurate_seek','-threads:v',str(dec),'-thread_type','frame','-i',src,'-filter_complex_threads',str(graph),
                 '-filter_complex',f'[0:v]scale=1920:1080:{f},split=2[l][p];[p]scale=960:540:{f}[s]']
            for label,out in [('l',lp),('s',spth)]:
                cmd+=['-map',f'[{label}]','-an','-sn','-dn','-frames:v','1','-fps_mode','passthrough',
                      '-c:v','rawvideo','-threads:v','1','-pix_fmt','yuv420p','-enc_time_base','1/12288']
                if label=='l':cmd+=['-stats_enc_pre',str(stats),'-stats_enc_pre_fmt','{pts} {tb}']
                cmd+=['-f','rawvideo',str(out)]
            sp.run(cmd,check=True)
            v,tb=stats.read_text().split(); assert Fraction(tb)==TB
            v=int(v); assert v*TB>=Fraction(t); pts.append(v)
            for output,fout,n in [(lp,a,3110400),(spth,b,777600)]:
                assert output.stat().st_size==n
                with output.open('rb') as f:shutil.copyfileobj(f,fout,1024*1024)
                output.unlink()
            stats.unlink()
        for f in (a,b): f.flush();os.fsync(f.fileno())
    parts.rmdir()
    with (path/'pts.json').open('x') as f:
        json.dump({'time_base':str(TB),'pts':pts},f);f.flush();os.fsync(f.fileno())
    d=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(d)
    finally:os.close(d)
    print(pts,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('ffmpeg','input','output'):p.add_argument('--'+n,required=True)
    for n in ('dec','sw','graph'):p.add_argument('--'+n,type=int,required=True)
    a=p.parse_args()
    run(a.ffmpeg,a.input,Path(a.output),a.dec,a.sw,a.graph)
