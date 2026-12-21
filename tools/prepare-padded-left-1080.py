import argparse,hashlib,json,os,subprocess
from pathlib import Path
import numpy as np

W,H=3840,2160
dims=[(W,H,4096),(W//2,H//2,2048),(W//2,H//2,2048)]
size=W*H*3//2
p=argparse.ArgumentParser(description="Prepare the exact alpha.21 LEFT holdout from the original NASA source.")
p.add_argument('--ffmpeg-build',type=Path,required=True)
p.add_argument('--source',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--runtime-lib-dir',type=Path,action='append',default=[])
a=p.parse_args()
dst=a.output.resolve()
dst.mkdir(mode=0o700)
ff=a.ffmpeg_build.resolve(strict=True)/'ffmpeg'
env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LD_LIBRARY_PATH':':'.join(str(x) for x in [*sorted(ff.parent.glob('lib*')),*a.runtime_lib_dir] if x.is_dir())}
assert 'ffmpeg version 9.1' in subprocess.check_output([ff,'-version'],env=env,text=True)

def box(a):
    b=a.astype(np.uint32)
    return ((b[::2,::2]+b[::2,1::2]+b[1::2,::2]+b[1::2,1::2]+2)>>2).astype(np.uint8)
def left(a):
    b=a.astype(np.uint32)
    v=np.empty((a.shape[0],a.shape[1]//2),dtype=np.uint32)
    v[:,0]=(9362*b[:,0]+7022*b[:,1])>>7
    v[:,1:]=16*(b[:,1:-1:2]+4*b[:,2::2]+3*b[:,3::2])
    o=((v[::2]>>5)+(v[1::2]>>5)+4)>>3
    o[-1]=(v[-2]+v[-1]+128)>>8
    return o.astype(np.uint8)
def nv(y,u,v):
    uv=np.empty((u.shape[0],2*u.shape[1]),np.uint8)
    uv[:,::2]=u; uv[:,1::2]=v
    return y.tobytes()+uv.tobytes()
def digest(path):
    with path.open('rb') as r:
        return hashlib.file_digest(r,'sha256').hexdigest()

for k in ('landing',):
    rng=np.random.Generator(np.random.PCG64(1220739))
    file=a.source.resolve(strict=True)
    reference={'source_sha256':'bf2622fc1933d58c00987571f20667d65f8b751d4eb25bed9c7b4e67c98dadc9','frames':72,'source_start_s':12,'strides':[4096,2048,2048]}
    assert digest(file)==reference['source_sha256'],(k,'original bytes differ')
    N=reference['frames']; offset=reference['source_start_s']
    assert N in (72,96) and reference['strides']==[4096,2048,2048]
    with (dst/(k+'.prepare.log')).open('xb') as log:
        s=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,pix_fmt,chroma_location,field_order,avg_frame_rate','-of','json',file],text=True)
        meta=json.loads(s)['streams'][0]
        assert all(meta.get(i)==j for i,j in dict(width=W,height=H,pix_fmt='yuv420p',chroma_location='left',field_order='progressive').items()),meta
        cmd=[ff,'-nostdin','-v','error','-ss',str(offset),'-i',file,'-map','0:v:0','-frames:v',str(N),'-an','-sn','-dn','-fps_mode','passthrough','-pix_fmt','yuv420p','-c:v','rawvideo','-f','rawvideo','pipe:1']
        f=dst/'holdout.4096-2048-2048.i420'
        h=hashlib.sha256(); h2=hashlib.sha256(); hi=hashlib.sha256(); hq=hashlib.sha256()
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=log,env=env) as child, f.with_suffix('.i420.tmp').open('xb') as sink:
            for i in range(N):
                b=child.stdout.read(size)
                assert len(b)==size,(k,i,len(b))
                h2.update(b)
                yuv=[]; pos=0
                for w,g,stride in dims:
                    plane=np.frombuffer(b,np.uint8,count=w*g,offset=pos).reshape(g,w)
                    pos+=w*g;yuv.append(plane)
                    out=np.empty((g,stride),np.uint8)
                    out[:,:w]=plane
                    out[:,w:]=rng.integers(0,256,(g,stride-w),dtype=np.uint8)
                    packed=out.tobytes();h.update(packed);sink.write(packed)
                half=(box(yuv[0]),left(yuv[1]),left(yuv[2]))
                quarter=(box(half[0]),left(half[1]),left(half[2]))
                hi.update(nv(*half)); hq.update(nv(*quarter))
            assert child.stdout.read(1)==b'' and child.wait()==0,k
        m={'frames':N,'bytes':N*(4096*2160+2*2048*1080),'strides':[4096,2048,2048],'padded':h.hexdigest(),'source_sha256':digest(file),'decoded_sha256':h2.hexdigest(),'expected_outputs':[hi.hexdigest(),hq.hexdigest()],'source_start_s':offset,'source_meta':meta,'input_rate':meta['avg_frame_rate']}
        assert m['source_sha256']==reference['source_sha256'] and m['bytes']==955514880
        assert m['padded']=='5fbd9ff228bb61e72a0959481077073a0f29af3eac6a3fa3436ddd3a6c734f07'
        assert m['expected_outputs'][0]=='8472f22a53d95df035a4c4ca61cf4b17b2a8463514adaf8f28f1817340970226'
        os.rename(f.with_suffix('.i420.tmp'),f)
        (dst/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
        print(k,json.dumps(m),flush=True)
