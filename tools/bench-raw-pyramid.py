from pathlib import Path
import argparse,ctypes,itertools,os,json,sys,subprocess as sp,random,statistics as st,time,hashlib,tempfile

parser=argparse.ArgumentParser(description="Benchmark the raw CENTER pyramid and a matching FFmpeg split graph.")
parser.add_argument("--ffmpeg",type=Path,required=True)
parser.add_argument("--pyramid",type=Path,required=True)
parser.add_argument("--input",type=Path,required=True)
parser.add_argument("--oracle-hashes",type=Path,required=True,help="Two hashes, 1080p then 540p, pinned by the independent oracle.")
parser.add_argument("--new-output-dir",type=Path,required=True)
parser.add_argument("--cpus",required=True,help="Four available logical CPUs, e.g. 2,3,4,5.")
args=parser.parse_args()
cpus4=args.cpus.split(",")
if len(cpus4)!=4 or len(set(cpus4))!=4 or not all(c.isdecimal() for c in cpus4):
    parser.error("Specify four distinct logical CPUs.")
ff=str(args.ffmpeg.resolve(strict=True))
launcher=str(args.pyramid.resolve(strict=True))
rng=random.Random(221220)
base=args.new_output_dir.resolve()
base.mkdir(mode=0o700)
src=str(args.input.resolve(strict=True))
frames=24
def hashfile(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
assert Path(src).stat().st_size==frames*12441600
expected=[line.split()[0] for line in args.oracle_hashes.read_text().splitlines() if line.strip()]
assert len(expected)==2
promote=ctypes.CDLL(None,use_errno=True).renameat2
promote.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)
promote.restype=ctypes.c_int
assert len(expected)==2
def run(cpus,lane,phase,block,slot):
    with tempfile.TemporaryDirectory(prefix='pair-',dir=base) as tdir:
        tmp=Path(tdir)
        final=tmp/'result'
        stage=tmp/'stage'
        made=final if lane=='R' else stage
        f,q=map(str,(made/'half-1920x1080.i420',made/'quarter-960x540.i420'))
        t0=time.monotonic_ns()
        affinity=['/usr/bin/taskset','-c',cpus]
        if lane=='R':
            cmd=affinity+[launcher,'--input',src,'--output-dir',str(final),'--chroma-center','--json']
        else:
            sw,filter_threads=lane
            stage.mkdir(mode=0o700)
            graph=(f'[0:v]scale=1920:1080:flags=area:threads={sw}:in_chroma_loc=center:out_chroma_loc=center,split=2[a][b];'
                   f'[b]scale=960:540:flags=area:threads={sw}:in_chroma_loc=center:out_chroma_loc=center[c]')
            cmd=affinity+[ff,'-nostdin','-v','error','-n','-f','rawvideo','-pixel_format','yuv420p',
                 '-video_size','3840x2160','-chroma_sample_location','center','-i',src,'-filter_complex_threads',str(filter_threads),'-filter_complex',graph,
                 '-map','[a]','-c:v','rawvideo','-threads:v','1','-pix_fmt','yuv420p','-f','rawvideo',f,
                 '-map','[c]','-c:v','rawvideo','-threads:v','1','-pix_fmt','yuv420p','-f','rawvideo',q]
        p=sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.PIPE)
        _,status,ru=os.wait4(p.pid,0); p.returncode=os.waitstatus_to_exitcode(status)
        out,err=p.communicate()
        assert p.returncode==0 and not err,(lane,p.returncode,err)
        if lane!='R':
            assert not out
            assert promote(-100,os.fsencode(stage),-100,os.fsencode(final),1)==0,ctypes.get_errno()
        elapsed=time.monotonic_ns()-t0
        if lane=='R':
            report=json.loads(out)
            assert report['frames']==frames and report['status']=='ok' and report['half']=='half-1920x1080.i420' and report['quarter']=='quarter-960x540.i420',report
        f,q=map(str,(final/'half-1920x1080.i420',final/'quarter-960x540.i420'))
        assert Path(f).stat().st_size==frames*3110400 and Path(q).stat().st_size==frames*777600
        actual=[hashfile(v) for v in (f,q)]
        assert actual==expected,(cpus,lane,actual,expected)
    m=dict(cpus=cpus,lane=lane,phase=phase,block=block,slot=slot,ns=elapsed,
           cpu_s=ru.ru_utime+ru.ru_stime,rss_kib=ru.ru_maxrss,sha256=actual)
    with (base/'runs.jsonl').open('a') as f: print(json.dumps(m),file=f,flush=True)
    return elapsed

for cpu,best in ((cpus4[0],(1,1)),(args.cpus,(4,4))):
    run(cpu,'R','warm',0,0)
    run(cpu,best,'warm',0,1)
    print('Frozen reference:',cpu,best,flush=True)
    starts=['R',best]*5
    rng.shuffle(starts)
    for i,first in enumerate(starts):
        other=best if first=='R' else 'R'
        run(cpu,first,'paired',i,0)
        run(cpu,other,'paired',i,1)
(base/'COMPLETE').write_text('10 exact matched pairs per CPU budget (frozen reference)\n')
