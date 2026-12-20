"""Bounded parallel stream-select reference for dense CFR32 benchmark only."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal,localcontext,ROUND_FLOOR
from fractions import Fraction
import importlib.util,json,math,os,shutil,subprocess as sp
from pathlib import Path
source=Path(__file__).with_name('ffmpeg-dense-select.py')
spec=importlib.util.spec_from_file_location('fixed_dense',source)
dense=importlib.util.module_from_spec(spec);spec.loader.exec_module(dense)
def timearg(t):
    q=Fraction(t)
    with localcontext() as c:
        c.prec=32
        return str((Decimal(q.numerator)/Decimal(q.denominator)).quantize(Decimal('0.000001'),rounding=ROUND_FLOOR))
def run(ff,src,dest,workers,dec):
    d=Path(dest);stage=d.with_name(d.name+'.stage')
    assert not os.path.lexists(d)
    assert workers*dec==4 and len(dense.TASKS)>=workers
    stage.mkdir(mode=0o700)
    stage_parts=stage/'parts';stage_parts.mkdir()
    q,r=divmod(len(dense.TASKS),workers)
    edges=[i*q+min(i,r) for i in range(workers+1)]
    def part(i):
        part_dir=stage_parts/str(i);part_dir.mkdir()
        tasks=dense.TASKS[edges[i]:edges[i+1]]
        ticks=[math.ceil(q/dense.TB) for q in tasks]
        select='+'.join(f'between(pts,{t},{t+511})' for t in ticks)
        sw='flags=area:threads=1:in_chroma_loc=center:out_chroma_loc=center'
        graph=f"[0:v]select='{select}',scale=1920:1080:{sw},split=2[a][b];[b]scale=960:540:{sw}[c]"
        args=[ff,'-nostdin','-hide_banner','-loglevel','error','-n','-copyts','-ss',timearg(tasks[0]),
              '-accurate_seek','-threads:v',str(dec),'-thread_type','frame','-i',src,'-filter_complex_threads','1',
              '-filter_complex',graph]
        for label,mode in (('a','1080'),('c','540')):
            args+=['-map',f'[{label}]','-an','-sn','-dn','-fps_mode','passthrough','-frames:v',str(len(ticks)),
              '-c:v','rawvideo','-threads:v','1','-enc_time_base','1/12288','-pix_fmt','yuv420p',
              '-stats_enc_pre',str(part_dir/(mode+'.pts')),'-stats_enc_pre_fmt','{pts} {tb}',
              '-f','rawvideo',str(part_dir/('out.'+mode))]
        sp.run(args,check=True)
        stamps=[]
        for mode,n in (('1080',3110400),('540',777600)):
            assert (part_dir/('out.'+mode)).stat().st_size==n*len(ticks)
            q=[(int(pts),Fraction(tb)) for pts,tb in (s.split() for s in (part_dir/(mode+'.pts')).read_text().splitlines())]
            assert len(q)==len(ticks) and all(t<=pt<t+512 and tb==dense.TB for (pt,tb),t in zip(q,ticks))
            stamps.append([pt for pt,_ in q])
        assert stamps[0]==stamps[1]
        return part_dir,stamps[0]
    with ThreadPoolExecutor(max_workers=workers) as group:
        results=list(group.map(part,range(workers)))
    for mode in ('1080','540'):
        with (stage/('out.'+mode)).open('xb') as p:
            for folder,_ in results:
                with (folder/('out.'+mode)).open('rb') as f:shutil.copyfileobj(f,p,1024*1024)
            p.flush();os.fsync(p.fileno())
    points=[x for _,p in results for x in p]
    assert len(points)==len(dense.TASKS) and all(y>x for x,y in zip(points,points[1:]))
    with (stage/'pts.json').open('x') as p:
        json.dump(dict(time_base=str(dense.TB),pts=points),p)
        p.flush();os.fsync(p.fileno())
    shutil.rmtree(stage_parts)
    fd=os.open(stage,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    assert not os.path.lexists(d)
    stage.rename(d)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('ffmpeg','input','output'):p.add_argument('--'+n,required=True)
    p.add_argument('--lane',choices=('group22','group41'),required=True)
    a=p.parse_args();run(a.ffmpeg,a.input,a.output,int(a.lane[-2]),int(a.lane[-1]))
