import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
exe,public=(Path(v).resolve() for v in sys.argv[1:3])
frames=3110400
def invoke(args):
    r=subprocess.run(args,capture_output=True)
    assert r.returncode==0,(r.returncode,r.stdout,r.stderr)
    return json.loads(r.stdout)
with tempfile.TemporaryDirectory(prefix='rvl-native-batch-') as td:
 d=Path(td); m=d/'requests.tsv'; m.write_text('first\t0/1,1/8,1/4\nsecond\t1/8,1/4,1/2\n')
 for role,subdir in [('center','sample'),('left','sample-left')]:
    clip=public/subdir/'clip.mp4'
    assert hashlib.sha256(clip.read_bytes()).hexdigest()==(public/subdir/'clip.sha256').read_text().split()[0]
    dest=d/role; raw=d/(role+'-reference'); legacy=d/(role+'-legacy')
    argv=['--input',str(clip),'--times','0/1,1/8,1/4,1/2','--chroma',role,'--outputs','1080','--parallel','4','--decode-mode','cfr24']
    assert invoke([str(public/'bin/rvl-preview'),*argv,'--output-dir',str(raw)])['decode_route']=='cfr24'
    assert invoke([str(exe),*argv,'--output-dir',str(legacy)])['decode_route']=='cfr24'
    for filename in ('out.1080','pts.json'):assert (raw/filename).read_bytes()==(legacy/filename).read_bytes()
    allpts=json.loads((raw/'pts.json').read_text()); original=(raw/'out.1080').read_bytes()
    cmd=[str(exe),'batch','--input',str(clip),'--manifest',str(m),'--output-dir',str(dest),'--chroma',role]
    if role=='left':
        procs=[subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE) for _ in range(2)]
        outcomes=[(p,*p.communicate()) for p in procs]
        assert sorted(p.returncode for p,_,_ in outcomes)==[0,2],outcomes
        (success,)=tuple(stdout for p,stdout,stderr in outcomes if p.returncode==0)
        (blocked,)=tuple(stderr for p,stdout,stderr in outcomes if p.returncode==2)
        assert json.loads(blocked)['error']=='output_exists',blocked
        rep=json.loads(success)
    else: rep=invoke(cmd)
    assert rep==dict(ok=True,jobs=2,unique_frames=4,decode_route='cfr24'),rep
    assert sorted(f.name for f in dest.iterdir())==['first','second']
    for job,indexes in [('first',(0,1,2)),('second',(1,2,3))]:
        p=dest/job
        assert sorted(f.name for f in p.iterdir())==['out.1080','pts.json']
        assert (p/'out.1080').read_bytes()==b''.join(original[i*frames:(i+1)*frames] for i in indexes)
        assert json.loads((p/'pts.json').read_text())==dict(time_base=allpts['time_base'],pts=[allpts['pts'][i] for i in indexes])
    assert not list(d.glob('.rvl-batch-*'))
    print(role,'pixel bytes and PTS exact; old command unchanged',flush=True)
