"""Unchanged pinned FFmpeg CLI dense same-output comparator."""
import argparse,json,math,os,subprocess as sp
from fractions import Fraction
from decimal import Decimal, localcontext, ROUND_FLOOR
from pathlib import Path
TB=Fraction(1,12288)
TASKS=tuple(Fraction(1,4)+Fraction(37*j,20) for j in range(25,32))
def sync_file(path):
    fd=os.open(path,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
def run(ff,src,dest,dec,ft):
    dst=Path(dest);stage=dst.with_name(dst.name+'.stage')
    assert not os.path.lexists(dst)
    stage.mkdir(mode=0o700)
    # For the frozen CFR24 input, every [ceil(t/tb), ceil(t/tb)+512)
    # includes exactly the first displayed frame at or after the target.
    ticks=[math.ceil(q/TB) for q in TASKS]
    assert ticks[0]>=0 and all(y-x>512 for x,y in zip(ticks,ticks[1:]))
    select='+'.join(f'between(pts,{x},{x+511})' for x in ticks)
    sw=f'flags=area:threads={ft}:in_chroma_loc=center:out_chroma_loc=center'
    graph=f"[0:v]select='{select}',scale=1920:1080:{sw},split=2[a][b];[b]scale=960:540:{sw}[c]"
    with localcontext() as c:
        c.prec=32
        seek=str((Decimal(TASKS[0].numerator)/Decimal(TASKS[0].denominator)).quantize(Decimal('0.000001'),rounding=ROUND_FLOOR))
    args=[ff,'-nostdin' ,'-hide_banner','-loglevel','error','-n','-copyts','-ss',seek,'-accurate_seek','-threads:v',str(dec),
          '-thread_type','frame','-i',src,'-filter_complex_threads','2','-filter_complex',graph]
    for lab,n in (('a','1080'),('c','540')):
        args+=['-map',f'[{lab}]','-an','-sn','-dn','-fps_mode','passthrough','-frames:v',str(len(ticks)),
               '-c:v','rawvideo','-threads:v','1','-enc_time_base','1/12288','-pix_fmt','yuv420p',
               '-stats_enc_pre',str(stage/(n+'.stats')),'-stats_enc_pre_fmt','{pts} {tb}',
               '-f','rawvideo',str(stage/('out.'+n))]
    sp.run(args,check=True)
    all_pts=[]
    for size,n in ((3110400,'1080'),(777600,'540')):
        f=stage/('out.'+n);assert f.stat().st_size==len(ticks)*size
        stats=stage/(n+'.stats')
        z=[(int(pt),Fraction(tb)) for pt,tb in (s.split() for s in stats.read_text().splitlines())]
        assert len(z)==len(ticks)
        assert all(t<=r<t+512 and tb==TB for t,(r,tb) in zip(ticks,z))
        all_pts.append([r for r,_ in z]);stats.unlink();sync_file(f)
    assert all_pts[0]==all_pts[1]
    with (stage/'pts.json').open('x') as p:
        json.dump(dict(time_base=str(TB),pts=all_pts[0]),p)
        p.flush();os.fsync(p.fileno())
    fd=os.open(stage,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    assert not os.path.lexists(dst)
    stage.rename(dst)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('ffmpeg','input','output'):p.add_argument('--'+n,required=True)
    for n in ('decode','scale'):p.add_argument('--'+n,type=int,choices=(1,2,3,4),required=True)
    a=p.parse_args();run(a.ffmpeg,a.input,a.output,a.decode,a.scale)
