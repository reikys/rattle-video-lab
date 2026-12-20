"""Conservative diagnostic of IDR packet anchors in known local MP4 inputs."""
from pathlib import Path
import argparse,json,re,subprocess as sp

def report(ffprobe,src,args):
    return json.loads(sp.check_output([ffprobe,'-v','error','-select_streams','v:0',
        *args,'-of','json',str(src)]))

def hex_avcc(q):
    chunks=[]
    for z in q.splitlines():
        if not z.strip():continue
        m=re.fullmatch(r'([0-9A-Fa-f]{8}):\s+([0-9A-Fa-f ]+?)(?:  .*|$)',z)
        if not m or int(m[1],16)!=sum(map(len,chunks)):raise ValueError('bad extradata dump')
        chunks.append(bytes.fromhex(m[2]))
    v=b''.join(chunks)
    if len(v)<7 or v[0]!=1 or v[4]&0xfc!=0xfc:raise ValueError('non-avcC format')
    n=1+(v[4]&3)
    if n not in (1,2,4):raise ValueError('nonstandard NAL length width')
    return n

def idr_only(data,n):
    pos=0; idrs=0
    while pos<len(data):
        end=pos+n
        if end>len(data):return False
        size=int.from_bytes(data[pos:end],'big')
        pos=end
        if size<1 or pos+size>len(data) or data[pos]&0x80:return False
        kind=data[pos]&31
        if kind==5:
            if not data[pos]&0x60:return False
            idrs+=1
        elif kind not in (6,7,8,9,12):
            # Reject non-IDR VCL, end-sequence or extension NALs in anchors.
            return False
        pos+=size
    return bool(idrs)

def find(ffprobe,src):
    info=report(ffprobe,src,['-show_streams','-show_data','-show_entries',
                  'stream=codec_name,codec_tag_string,extradata,time_base,start_pts'])
    streams=info.get('streams',[])
    if len(streams)!=1 or streams[0].get('codec_name')!='h264' or streams[0].get('codec_tag_string') not in ('avc1','avc3'):
        raise ValueError('requires one selected AVC stream')
    s=streams[0]
    n=hex_avcc(s['extradata'])
    rows=report(ffprobe,src,['-show_packets','-show_entries','packet=pts,dts,pos,size,flags'])['packets']
    anchors=[]; rejected=[]
    with src.open('rb') as f:
        size=src.stat().st_size
        for q in rows:
            if 'K' not in q.get('flags',''):continue
            p,sz=int(q['pos']),int(q['size'])
            if not 0<=p<size or not 0<sz<=min(size-p,16*1024*1024):raise ValueError('invalid packet bounds')
            f.seek(p)
            data=f.read(sz)
            v={a:int(q[a]) for a in ('pts','dts','pos','size')}
            (anchors if idr_only(data,n) else rejected).append(v)
    if not anchors or len(set(q['pts'] for q in anchors))!=len(anchors):
        raise ValueError('no unambiguous verified IDR anchors')
    return {'time_base':s['time_base'],'pkt_length_bytes':n,'idr_anchors':anchors,'unproven_key_flags':rejected}

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--ffprobe',required=True)
    a.add_argument('input',type=Path)
    s=a.parse_args()
    f=s.input.resolve(strict=True)
    if not f.is_file():raise SystemExit('input is not regular')
    print(json.dumps(find(s.ffprobe,f),indent=2))
