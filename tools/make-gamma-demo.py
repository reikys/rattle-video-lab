"""Generate a synthetic packed CENTER I420 input and independent two-stage checksums."""
import hashlib,json,math,sys
from pathlib import Path
d=Path(sys.argv[1]);d.mkdir(parents=True,exist_ok=False)
def src(w,h,s,m):
    rows=range(256)
    pool=[bytes((m*i+q*11+s*7)&255 for i in range(w)) for q in rows]
    return b''.join(pool[q%256] for q in range(h))
def half(p,w,h):
    out=bytearray()
    for y in range(0,h,2):
        a,b=p[y*w:(y+1)*w],p[(y+1)*w:(y+2)*w]
        out.extend((i+j+k+l+2)>>2 for i,j,k,l in zip(a[::2],a[1::2],b[::2],b[1::2]))
    return bytes(out)
def nv12(p):
    y,u,v=p
    uv=bytearray(2*len(u));uv[::2],uv[1::2]=u,v
    return y+uv
dims=[(3840,2160),(1920,1080),(1920,1080)]
full=[src(w,h,91+i,m) for i,((w,h),m) in enumerate(zip(dims,(7,5,13)))]
mid=[half(x,w,h) for x,(w,h) in zip(full,dims)]
low=[half(x,w//2,h//2) for x,(w,h) in zip(mid,dims)]
(d/'one-4k-center.i420').write_bytes(b''.join(full))
ans={'half-1920x1080.nv12':hashlib.sha256(nv12(mid)).hexdigest(),'quarter-960x540.nv12':hashlib.sha256(nv12(low)).hexdigest()}
table=bytes(math.floor(255*pow(i/255,0.8)+0.5) for i in range(256))
gamma_ans={'half-1920x1080.nv12':hashlib.sha256(nv12([mid[0].translate(table), *mid[1:]])).hexdigest(),'quarter-960x540.nv12':hashlib.sha256(nv12([low[0].translate(table), *low[1:]])).hexdigest()}
(d/'gamma08-expected.sha256').write_text(''.join(f'{h}  {name}\n' for name,h in gamma_ans.items()))
(d/'expected.sha256').write_text(''.join(f'{h}  {name}\n' for name,h in ans.items()))
(d/'fixture.json').write_text(json.dumps(dict(width=3840,height=2160,frames=1,pixel_format='packed I420',chroma='CENTER',outputs=ans),indent=2)+'\n')
