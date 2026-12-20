"""Pinned CLI comparator for one output. Known normalized CFR fixtures only."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, ROUND_FLOOR, localcontext
from fractions import Fraction
import json,math,os,shutil,subprocess as sp
from pathlib import Path

TASKS=('21/100','11/5','541/100','46/5','59/5','801/50','92/5')
TB=Fraction(1,12288)
B=3110400
def sec(t):
    q=Fraction(t)
    with localcontext() as c:
        c.prec=30
        return str((Decimal(q.numerator)/Decimal(q.denominator)).quantize(Decimal('0.000001'),rounding=ROUND_FLOOR))
def sync_dir(p):
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
def run(ff,src,dst,lane):
    d=dst.with_name(dst.name+'.stage')
    d.mkdir(mode=0o700,exist_ok=False); part=d/'parts';part.mkdir()
    base=[ff,'-nostdin','-hide_banner','-loglevel','error','-n','-copyts']
    scale='scale=1920:1080:flags=area:threads=2:in_chroma_loc=left:out_chroma_loc=left'
    def input_args(t,n):
        return (['-ss',sec(t),'-accurate_seek'] if t else [])+['-threads:v',str(n),'-thread_type','frame','-i',src]
    def output(i,inmap):
        return ['-map',inmap,'-an','-sn','-dn','-frames:v','1','-fps_mode','passthrough','-c:v','rawvideo',
                '-threads:v','1','-pix_fmt','yuv420p','-enc_time_base','1/12288','-stats_enc_pre',
                str(part/f'{i}.pts'),'-stats_enc_pre_fmt','{pts} {tb}','-f','rawvideo',str(part/f'{i}.raw')]
    if lane.startswith('each'):
        for i,t in enumerate(TASKS):
            args=base+input_args(t,int(lane[-1]))+['-filter_complex_threads','1','-filter_complex',f'[0:v]{scale}[p]']+output(i,'[p]')
            sp.run(args,check=True)
    elif lane in ('parallel22','parallel41'):
        pool,threads=(int(lane[-2]),int(lane[-1]))
        # All children inherit the same total 4-logical-CPU affinity.
        # Pre-reserve separate file/PTS slots and merge in request order.
        one=scale.replace('threads=2','threads=1')
        def one_job(item):
            i,t=item
            args=base+input_args(t,threads)+['-filter_complex_threads','1','-filter_complex',f'[0:v]{one}[p]']+output(i,'[p]')
            sp.run(args,check=True)
        with ThreadPoolExecutor(max_workers=pool) as executor:
            tuple(executor.map(one_job,enumerate(TASKS)))
    elif lane=='multi1':
        args=base[:]
        for t in TASKS:args+=input_args(t,1)
        args+=['-filter_complex_threads','2','-filter_complex',
               ';'.join(f'[{i}:v]{scale}[p{i}]' for i in range(len(TASKS)))]
        for i,t in enumerate(TASKS):args+=output(i,f'[p{i}]')
        sp.run(args,check=True)
    elif lane=='full4':
        links=''.join(f'[u{i}]' for i in range(len(TASKS)))
        graph=[f'[0:v]split={len(TASKS)}{links}']
        # All admitted benchmark sources were independently verified CFR24.
        # One frame from each half-open interval at the request lower bound.
        for i,t in enumerate(TASKS):
            floor=math.ceil(Fraction(t)/TB)
            graph.append(f'[u{i}]trim=start_pts={floor}:end_pts={floor+512},{scale}[p{i}]')
        args=base+input_args(None,4)+['-filter_complex_threads','2','-filter_complex',';'.join(graph)]
        for i in range(len(TASKS)):args+=output(i,f'[p{i}]')
        sp.run(args,check=True)
    else:raise ValueError(lane)
    selected=[]
    with (d/'out.1080').open('xb') as w:
        for i,t in enumerate(TASKS):
            s=part/f'{i}.raw'; assert s.stat().st_size==B
            val,tb=(part/f'{i}.pts').read_text().split()
            assert Fraction(tb)==TB and int(val)*TB>=Fraction(t)
            selected.append(int(val))
            with s.open('rb') as r:shutil.copyfileobj(r,w,1024*1024)
        w.flush();os.fsync(w.fileno())
    shutil.rmtree(part)
    with (d/'pts.json').open('x') as f:
        json.dump(dict(time_base=str(TB),pts=selected),f);f.flush();os.fsync(f.fileno())
    sync_dir(d)
    assert not os.path.lexists(dst)
    d.rename(dst)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('ffmpeg','input','output','lane'):p.add_argument('--'+k,required=True)
    a=p.parse_args();run(a.ffmpeg,a.input,Path(a.output),a.lane)
