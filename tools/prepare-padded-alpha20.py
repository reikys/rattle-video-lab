import argparse,hashlib,json,os,subprocess
from pathlib import Path
import numpy as np

W,H=3840,2160
dims=[(W,H,4096),(W//2,H//2,2048),(W//2,H//2,2048)]
size=W*H*3//2
p=argparse.ArgumentParser(description="Stage native LEFT inputs from the documented original videos.")
for flag in ('ffmpeg-build','manifest','output','iss','aurora','earthday','lucy'):
    p.add_argument('--'+flag,type=Path,required=True)
p.add_argument('--verify-only',action='store_true',help='Regenerate and hash each output without storing raw fixtures')
a=p.parse_args()
manifest=json.loads(a.manifest.read_text())
dst=a.output.resolve()
dst.mkdir(mode=0o700)
ff=a.ffmpeg_build.resolve(strict=True)/'ffmpeg'
env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LD_LIBRARY_PATH':':'.join(str(x) for x in sorted(ff.parent.glob('lib*')) if x.is_dir())}
assert 'ffmpeg version 9.1' in subprocess.check_output([ff,'-version'],env=env,text=True)
rng=np.random.Generator(np.random.PCG64(1220391))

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

for k in ('iss','aurora','earthday','lucy'):
    if k=='lucy':rng=np.random.Generator(np.random.PCG64(1220481))
    file=getattr(a,k).resolve(strict=True)
    reference=manifest['inputs'][k]
    assert digest(file)==reference['source_sha256'],(k,'original bytes differ')
    N=reference['frames']; offset=reference['source_start_s']
    assert N in (72,96) and reference['strides']==[4096,2048,2048]
    with (dst/(k+'.prepare.log')).open('xb') as log:
        s=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,pix_fmt,chroma_location,field_order,avg_frame_rate','-of','json',file],text=True)
        meta=json.loads(s)['streams'][0]
        assert all(meta.get(i)==j for i,j in dict(width=W,height=H,pix_fmt='yuv420p',chroma_location='left',field_order='progressive').items()),meta
        cmd=[ff,'-nostdin','-v','error','-ss',str(offset),'-i',file,'-map','0:v:0','-frames:v',str(N),'-an','-sn','-dn','-fps_mode','passthrough','-pix_fmt','yuv420p','-c:v','rawvideo','-f','rawvideo','pipe:1']
        f=dst/(k+'.4096-2048-2048.i420')
        h=hashlib.sha256(); h2=hashlib.sha256(); hi=hashlib.sha256(); hq=hashlib.sha256()
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=log,env=env) as child, (open(os.devnull,'wb') if a.verify_only else f.with_suffix('.i420.tmp').open('xb')) as sink:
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
        assert all(m[v]==reference[v] for v in ('bytes','padded','source_sha256','decoded_sha256','expected_outputs')), (k,m)
        if not a.verify_only:os.rename(f.with_suffix('.i420.tmp'),f)
        print(k,json.dumps(m),flush=True)
