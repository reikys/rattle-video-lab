"""Private timed payload; reads targets only, never expected PTS or pixel oracle."""
from pathlib import Path
from fractions import Fraction
import argparse,importlib.util,json,math,os,re,shutil,subprocess as sp
from targets import expression,group_request_ticks,groups
here=Path(__file__).resolve().parent

def module(filename):
    spec=importlib.util.spec_from_file_location(filename,here/filename)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
idr=module('idr-index.py')
ffcommon=module('compare-requests.py')

def timebase(fp,src):
    j=json.loads(sp.check_output([fp,'-v','error','-select_streams','v:0','-show_entries','stream=time_base,start_pts','-of','json',src]))
    s=j['streams'][0]
    if s.get('start_pts')!=0:raise ValueError('zero-origin contract')
    return Fraction(s['time_base'])

def run(a):
    src,ff,fp=a.input,a.ffmpeg,a.ffprobe
    if a.lane in ('indexed','grouped','multi'):
        m=idr.find(fp,Path(src))
        tb=Fraction(m['time_base'])
        ticks,anchors=group_request_ticks(tb,a.requests,m)
    else:
        tb=timebase(fp,src)
        ticks=[math.ceil(t/tb) for t in a.requests]
    if not ticks or len(ticks)>32 or not all(0<=t<2**53 for t in ticks) or not all(x<y for x,y in zip(ticks,ticks[1:])):
        raise ValueError('request ordering or bounds')
    dest=Path(a.output)
    dest.mkdir(exist_ok=False)
    v1080,v540=dest/'out.1080',dest/'out.540'
    pts=[]
    if a.lane in ('indexed','sequential'):
        e=dict(os.environ,RVL_INPUT=src,RVL_ALLOW_DUAL_4K='1',RVL_MAX_FRAMES='600',
            RVL_DECODE_THREADS='3',RVL_DECODE_THREAD_MODE='hybrid',RVL_PREVIEW_TRACE='1',
            RVL_PREVIEW_TIMEBASE=str(tb),RVL_PREVIEW_TICKS=','.join(map(str,ticks)))
        if a.lane=='indexed':
            e['RVL_PREVIEW_ANCHORS']=','.join(':'.join(str(q[k]) for k in ('pts','dts','pos','size')) for q in anchors)
        cmd=['/usr/bin/bash','-ec','exec 4>"$3"; exec "$1" >"$2"','bash',a.rattle,str(v1080),str(v540)]
        p=sp.run(cmd,stderr=sp.PIPE,env=e,check=True)
        for n,pval,tbstr in re.findall(rb'RVL_PREVIEW row=(\d+) pts=(\d+) tb=(\d+/\d+)',p.stderr):
            assert int(n)==len(pts) and Fraction(tbstr.decode())==tb
            pts.append(int(pval))
    elif a.lane=='multi':
        pieces=groups(ticks,anchors)
        cmd=[ff,'-nostdin','-loglevel','info','-n','-copyts']
        graph=[]; parts=[]
        for k,(anchor,lane_ticks) in enumerate(pieces.items()):
            cmd+=['-ss',ffcommon.points(Fraction(anchor)*tb),'-threads:v','1','-i',src]
            one,two=dest/f'{k}.1080',dest/f'{k}.540'
            parts.append((k,lane_ticks,one,two))
            graph.extend([
              f"[{k}:v:0]select='{expression(lane_ticks)}',showinfo@g{k}=checksum=0,scale=1920:1080:flags=area:threads=1:in_chroma_loc=center:out_chroma_loc=center,split=2[a{k}][b{k}]",
              f"[b{k}]scale=960:540:flags=area:threads=1:in_chroma_loc=center:out_chroma_loc=center[c{k}]"])
        cmd+=['-filter_complex_threads','4','-filter_complex',';'.join(graph)]
        for k,lane_ticks,one,two in parts:
            for label,target in ((f'a{k}',one),(f'c{k}',two)):
                cmd+=['-map',f'[{label}]','-frames:v',str(len(lane_ticks)),'-an','-sn','-dn',
                      '-fps_mode','passthrough','-c:v','rawvideo','-threads:v','1','-pix_fmt','yuv420p','-f','rawvideo',str(target)]
        p=sp.run(cmd,stderr=sp.PIPE,check=True)
        with v1080.open('xb') as f,v540.open('xb') as g:
            for k,lane_ticks,one,two in parts:
                pat=rb'\[showinfo@g'+str(k).encode()+rb' @ [^\]]+\]\s+n:\s*\d+\s+pts:\s*(\d+)'
                o=[int(i) for i in re.findall(pat,p.stderr)]
                assert len(o)==len(lane_ticks),(k,o,lane_ticks)
                pts+=o
                assert one.stat().st_size==len(o)*3110400 and two.stat().st_size==len(o)*777600
                with one.open('rb') as u,two.open('rb') as v:
                    shutil.copyfileobj(u,f,1024*1024);shutil.copyfileobj(v,g,1024*1024)
                one.unlink();two.unlink()
    else:
        if a.lane=='grouped':pieces=[(ffcommon.points(Fraction(k)*tb),t) for k,t in groups(ticks,anchors).items()]
        elif a.lane=='each':pieces=[(ffcommon.points(Fraction(t)*tb),[t]) for t in ticks]
        elif a.lane=='full':pieces=[(None,ticks)]
        else:raise ValueError(a.lane)
        pairs=[]
        for n,(seek,part) in enumerate(pieces):
            paths=(v1080,v540) if len(pieces)==1 else (dest/f'{n}.1080',dest/f'{n}.540')
            cmd=ffcommon.cmd(ff,src,part,len(part),paths,seek=seek,threads=a.decoders,sw=a.sws,filter_threads=a.graph)
            i=cmd.index('-filter_complex')+1
            cmd[i]=cmd[i].replace(',showinfo,',',showinfo=checksum=0,')
            p=sp.run(cmd,stderr=sp.PIPE,check=True)
            this=[int(q) for q in re.findall(rb'\bn:\s*\d+\s+pts:\s*(\d+)',p.stderr)]
            assert len(this)==len(part),(this,part)
            assert paths[0].stat().st_size==len(part)*3110400 and paths[1].stat().st_size==len(part)*777600
            pts.extend(this);pairs.append(paths)
        if len(pieces)>1:
            with v1080.open('xb') as f,v540.open('xb') as g:
                for a_path,b_path in pairs:
                    with a_path.open('rb') as one,b_path.open('rb') as two:
                        shutil.copyfileobj(one,f,1024*1024);shutil.copyfileobj(two,g,1024*1024)
                    a_path.unlink();b_path.unlink()
    assert len(pts)==len(ticks) and all(p>=t for p,t in zip(pts,ticks))
    assert all(x<y for x,y in zip(pts,pts[1:]))
    assert [v1080.stat().st_size,v540.stat().st_size]==[len(ticks)*3110400,len(ticks)*777600]
    (dest/'pts.json').write_text(json.dumps({'time_base':str(tb),'pts':pts})+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for q in ('ffmpeg','ffprobe','input','output','rattle'):p.add_argument('--'+q,required=True)
    p.add_argument('--lane',required=True,choices=['indexed','sequential','full','grouped','each','multi'])
    p.add_argument('--decoders',default=4,type=int,choices=range(1,5))
    p.add_argument('--sws',default=2,type=int,choices=range(1,5))
    p.add_argument('--graph',default=1,type=int,choices=range(1,5))
    p.add_argument('requests',type=Fraction,nargs='+')
    run(p.parse_args())
