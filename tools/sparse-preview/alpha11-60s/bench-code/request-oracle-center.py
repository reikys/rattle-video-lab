"""Independent sparse request oracle, not product code or a speed claim."""
from bisect import bisect_left
from fractions import Fraction
from pathlib import Path
import argparse,hashlib,json,os,subprocess as sp

def find_rows(ffprobe,src,requests):
    p=sp.run([ffprobe,'-v','error','-select_streams','v:0','-show_frames','-show_entries',
      'stream=codec_name,width,height,pix_fmt,chroma_location,time_base,start_pts:frame=pts,key_frame',
      '-of','json',src],check=True,capture_output=True)
    m=json.loads(p.stdout)
    if len(m['streams'])!=1 or not m['frames']: raise ValueError('missing selected video')
    s=m['streams'][0]
    if (s['codec_name'],s['width'],s['height'],s['pix_fmt'],s['chroma_location'],s['start_pts'])!=(
       'h264',3840,2160,'yuv420p','center',0):
        raise ValueError('oracle currently requires zero-origin 4K CENTER I420 H.264')
    tb=Fraction(s['time_base'])
    if tb<=0:raise ValueError('invalid timebase')
    values=[x['pts'] for x in m['frames']]
    if values[0]!=0 or any(x>=y for x,y in zip(values,values[1:])): raise ValueError('PTS ambiguous or non-increasing')
    pts=[x*tb for x in values]
    keys=[i for i,f in enumerate(m['frames']) if f['key_frame']==1]
    if not keys or keys[0]!=0:raise ValueError('no initial keyframe marker')
    rr=[]
    for now in requests:
        at=bisect_left(pts,now)
        if now<0 or at==len(pts): raise ValueError('request outside decoded timeline')
        index=bisect_left(keys,at)
        key=keys[index] if index<len(keys) and keys[index]==at else keys[index-1]
        rr.append(dict(request=str(now),index=at,pts=values[at],time=str(pts[at]),
            prior_keyframe_index=key,prior_keyframe_pts=values[key]))
    return dict(time_base=str(tb),input_frames=len(values),selected=rr,keyframe_indices=keys)

def exact(ff,src,plan,path):
    # Raw muxer has no timestamps. Hash extraction uses the already-verified
    # present-order frame ordinal; the presentation PTS stays in the manifest.
    opts=[ff,'-nostdin','-hide_banner','-v','error','-threads:v','4','-i',src,
          '-map','0:v:0','-an','-sn','-dn','-c:v','rawvideo','-threads:v','1',
          '-pix_fmt','yuv420p','-fps_mode','passthrough','-f','rawvideo','pipe:1']
    need={r['index'] for r in plan['selected']}
    size=3840*2160*3//2
    expected=0
    with sp.Popen(opts,stdout=sp.PIPE) as proc:
        while True:
            raw=proc.stdout.read(size)
            if not raw:break
            if len(raw)!=size:raise ValueError('truncated decoded plane')
            if expected in need: (path/f'{expected}.i420').write_bytes(raw)
            expected+=1
        if proc.wait():raise RuntimeError('oracle decode failed')
    if expected!=plan['input_frames']:raise ValueError('decoder count differs from oracle')
    with (path/'selected-4k.i420').open('xb') as out:
        for row in plan['selected']:
            chunk=(path/f"{row['index']}.i420").read_bytes()
            out.write(chunk)
            row['decoded_sha256']=hashlib.sha256(chunk).hexdigest()
    for i in need:(path/f'{i}.i420').unlink()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for q in ('ffmpeg','ffprobe','input','output'):p.add_argument('--'+q,required=True)
    p.add_argument('requests',nargs='+',type=Fraction)
    a=p.parse_args()
    if sorted(a.requests)!=a.requests:raise SystemExit('supply ordered requests')
    root=Path(a.output); root.mkdir(parents=True,exist_ok=False)
    plan=find_rows(a.ffprobe,a.input,a.requests)
    exact(a.ffmpeg,a.input,plan,root)
    (root/'manifest.json').write_text(json.dumps(plan,indent=2)+'\n')
