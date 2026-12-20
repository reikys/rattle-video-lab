"""Validate existing FFmpeg baselines. Never time a non-equivalent path."""
from fractions import Fraction
from pathlib import Path
from targets import expression,group_request_ticks,groups
import argparse,hashlib,json,re,subprocess as sp

def fmt_us(us): return f'{us//1000000}.{us%1000000:06}'
def points(seconds):
    ticks=seconds*1000000
    return fmt_us(max(0,(ticks.numerator//ticks.denominator)-1))
def read_hash(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def cmd(ff,src,pts,n,paths,seek=None,threads=4,sw=2,filter_threads=1,trace=True):
    p=[ff,'-nostdin','-v','info' if trace else 'error','-n','-copyts',
       '-threads:v',str(threads),'-thread_type','frame']
    if seek is not None:p+=['-ss',seek]
    p+=['-i',src,'-filter_complex_threads',str(filter_threads)]
    sel=expression(pts)
    graph=(f"[0:v:0]select='{sel}'"+ (',showinfo' if trace else '') +
           f",scale=1920:1080:flags=area:threads={sw}:in_chroma_loc=center:out_chroma_loc=center,split=2[a][b];"
           f"[b]scale=960:540:flags=area:threads={sw}:in_chroma_loc=center:out_chroma_loc=center[c]")
    p+=['-filter_complex',graph]
    for m,path in zip(('a','c'),paths):
        p+=['-map',f'[{m}]','-an','-sn','-dn','-frames:v',str(n),'-fps_mode','passthrough',
            '-c:v','rawvideo','-threads:v','1','-pix_fmt','yuv420p','-f','rawvideo',str(path)]
    return p

def validate(ff,src,plan,index,d,expected):
    rows=plan['selected']
    chosen=[r['pts'] for r in rows]
    if len(set(chosen))!=len(chosen):
        raise ValueError('comparator groups unique targets only; duplicate requests require testing exact output reuse')
    tb=Fraction(plan['time_base'])
    ticks,anchors=group_request_ticks(tb,[Fraction(r['request']) for r in rows],index)
    by_anchor=groups(ticks,anchors)
    assert all(abs(x)<2**53 for x in chosen)
    out={}
    for variant, chunks in [('full',[(None,ticks)]),
            ('grouped',[(points(k*tb),v) for k,v in by_anchor.items()]),
            ('per-request',[(points(ele*tb),[ele]) for ele in ticks])]:
        dd=d/variant; dd.mkdir(exist_ok=False)
        part=[]
        seen=[]
        for i,(seek,pt) in enumerate(chunks):
            paths=[dd/f'{i}.1080',dd/f'{i}.540']
            call=cmd(ff,src,pt,len(pt),paths,seek=seek)
            (dd/f'{i}.args.json').write_text(json.dumps(call,indent=2)+'\n')
            with (dd/f'{i}.log').open('wb') as f: sp.run(call,stderr=f,check=True)
            m=(dd/f'{i}.log').read_text()
            got=[int(i) for i in re.findall(r'\bn:\s*\d+\s+pts:\s*(\d+)',m)]
            want=chosen[len(seen):len(seen)+len(pt)]
            assert got==want,(variant,seek,got,want)
            assert [p.stat().st_size for p in paths]==[len(pt)*3110400,len(pt)*777600]
            seen+=got;part.append(paths)
        h=[hashlib.sha256(),hashlib.sha256()]
        for paths in part:
            for hh,p in zip(h,paths):hh.update(p.read_bytes());p.unlink()
        digests=[s.hexdigest() for s in h]
        assert seen==chosen and digests==expected,(variant,seen,digests,expected)
        out[variant]={'selected_pts':seen,'outputs_sha256':digests,'decoder_invocations':len(chunks)}
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for q in ('ffmpeg','input','oracle','index','output'):p.add_argument('--'+q,required=True)
    a=p.parse_args()
    o=Path(a.oracle);d=Path(a.output);d.mkdir(parents=True,exist_ok=False)
    j=json.loads((o/'manifest.json').read_text())
    exp=[read_hash(o/x) for x in ('oracle.1080','oracle.540')]
    res=validate(a.ffmpeg,a.input,j,json.loads(Path(a.index).read_text()),d,exp)
    print(json.dumps(res,indent=2))
