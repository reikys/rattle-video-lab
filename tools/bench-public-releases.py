import hashlib,json,os,random,statistics as st,subprocess as sp,time,sys
from pathlib import Path
if len(sys.argv) != 9:
    sys.exit("Usage: bench-public-releases.py INPUT FFmpeg NEW_RESULTS ALPHA1 ALPHA2 ALPHA3 ALPHA4 ALPHA5")
source=Path(sys.argv[1]).resolve(strict=True)
ff=Path(sys.argv[2]).resolve(strict=True)
results=Path(sys.argv[3]).resolve()
results.mkdir(mode=0o700)
oracle=results/'oracle.nv12'
base=[str(ff),'-hide_banner','-loglevel','error','-nostdin','-n','-f','rawvideo','-pix_fmt','yuv420p','-video_size','960x540','-i',str(source),'-vf','format=nv12','-threads:v','1','-pix_fmt','nv12','-f','rawvideo']
sp.run(base+[str(oracle)],check=True)
with oracle.open('rb') as f:
    reference=hashlib.file_digest(f,'sha256').hexdigest()
frames=24
size=960*540*frames*3//2
assert source.stat().st_size==size
with source.open('rb') as f:
    test_sha=hashlib.file_digest(f,'sha256').hexdigest()
vmap={}
for n in range(1,6):
    cli=Path(sys.argv[3+n]).resolve(strict=True)
    version=sp.check_output([str(cli),'--version'],text=True).strip()
    assert f'v0.1.0-alpha.{n}' in version,(n,version)
    vmap[str(n)]=str(cli)
rng=random.Random(12202343)
dest=results/'converted.nv12'
def test(lane, block, slot):
    assert not dest.exists()
    t=time.perf_counter_ns()
    if lane=='FFmpeg':
        cmd=base+[str(dest)]
    else:
        cmd=[vmap[lane],'--input',str(source),'--output',str(dest),'--width','960','--height','540','--json']
    p=sp.run(cmd,stdout=sp.PIPE,stderr=sp.PIPE)
    dt=(time.perf_counter_ns()-t)/1e6
    assert not p.returncode,(lane,p.returncode,p.stderr.decode(),p.stdout[:200])
    if lane!='FFmpeg':
        j=json.loads(p.stdout); assert j['frames']==frames and j['status']=='ok',j
    assert dest.stat().st_size==size,(lane,dest.stat().st_size)
    with dest.open('rb') as f:
        observed=hashlib.file_digest(f,'sha256').hexdigest()
    assert observed==reference,(lane,observed,reference)
    dest.unlink()
    data=dict(lane=lane,block=block,slot=slot,ms=dt,sha256=observed)
    with (results/'runs.jsonl').open('a') as f: print(json.dumps(data),file=f)
    return dt
lanes=list(vmap)+['FFmpeg']
for i,lane in enumerate(lanes): test(lane,-1,i)
blocks=[]
for i in range(12):
    order=lanes[:];rng.shuffle(order)
    blocks.append({lane:test(lane,i,j) for j,lane in enumerate(order)})
    print(f'block {i+1}: all six outputs byte-identical',flush=True)
def quant(values,p):
    x=sorted(values); i=(len(x)-1)*p; k=int(i)
    return x[k]+(x[min(k+1,len(x)-1)]-x[k])*(i-k)
rows={}
for lane in lanes:
    x=[b[lane] for b in blocks]
    ratios=[b['1']/b[lane] for b in blocks]
    boot=[st.median(rng.choices(ratios,k=len(ratios))) for _ in range(12000)]
    rows[lane]=dict(median_ms=st.median(x),p95_ms=quant(x,.95),
                    gain=st.median(ratios),lo=quant(boot,.025),hi=quant(boot,.975))
(results/'summary.json').write_text(json.dumps(dict(rows=rows,
                  input_sha256=test_sha,output_sha256=reference,n=len(blocks)),indent=2))
