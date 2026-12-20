"""Additional fair bounded FFmpeg dual control; no use of oracle timestamps."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util,json,os,shutil,subprocess as sp
from pathlib import Path
from fractions import Fraction
f=Path(__file__).with_name('ffmpeg-single-output-parallel.py')
spec=importlib.util.spec_from_file_location('comparison_common',f)
common=importlib.util.module_from_spec(spec);spec.loader.exec_module(common)
def lane(ff,src,dst,workers,threads):
    stage=dst.with_name(dst.name+'.stage');stage.mkdir(mode=0o700,exist_ok=False)
    parts=stage/'parts';parts.mkdir()
    sw='flags=area:threads=1:in_chroma_loc=left:out_chroma_loc=left'
    def job(pair):
        i,t=pair
        a=[ff,'-nostdin','-hide_banner','-v','error','-n','-copyts','-ss',common.sec(t),'-accurate_seek',
        '-threads:v',str(threads),'-thread_type','frame','-i',src,'-filter_complex_threads','1','-filter_complex',
        f'[0:v]scale=1920:1080:{sw},split=2[a][b];[b]scale=960:540:{sw}[c]']
        for label,kind in [('a','l'),('c','s')]:
            a+=['-map','['+label+']','-an','-sn','-dn','-frames:v','1','-fps_mode','passthrough',
                '-c:v','rawvideo','-threads:v','1','-pix_fmt','yuv420p','-enc_time_base','1/12288']
            if kind=='l':a+=['-stats_enc_pre',str(parts/f'{i}.pts'),'-stats_enc_pre_fmt','{pts} {tb}']
            a+=['-f','rawvideo',str(parts/f'{i}.{kind}')]
        sp.run(a,check=True)
    with ThreadPoolExecutor(max_workers=workers) as e:tuple(e.map(job,enumerate(common.TASKS)))
    for out,suf,size in [('out.1080','l',3110400),('out.540','s',777600)]:
        with (stage/out).open('xb') as w:
            for i,t in enumerate(common.TASKS):
                p=parts/f'{i}.{suf}'
                assert p.stat().st_size==size
                with p.open('rb') as r:shutil.copyfileobj(r,w,1024*1024)
            w.flush();os.fsync(w.fileno())
    pts=[]
    for i,t in enumerate(common.TASKS):
        z,tb=(parts/f'{i}.pts').read_text().split()
        assert int(z)*common.TB>=Fraction(t) and Fraction(tb)==common.TB
        pts.append(int(z))
    with (stage/'pts.json').open('x') as fd:
        json.dump(dict(time_base=str(common.TB),pts=pts),fd);fd.flush();os.fsync(fd.fileno())
    shutil.rmtree(parts);common.sync_dir(stage)
    assert not os.path.lexists(dst)
    stage.rename(dst)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('ffmpeg','input','output','lane'):p.add_argument('--'+n,required=True)
    a=p.parse_args();assert a.lane in ('parallel22','parallel41')
    lane(a.ffmpeg,a.input,Path(a.output),int(a.lane[-2]),int(a.lane[-1]))
