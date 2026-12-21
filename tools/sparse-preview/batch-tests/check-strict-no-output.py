import json,os,shutil,signal,subprocess,sys,tempfile,time
from pathlib import Path
candidate,public,fixture=(Path(x).resolve() for x in sys.argv[1:4])
with tempfile.TemporaryDirectory(prefix='rvl-batch-negative-') as tmp:
 d=Path(tmp); m=d/'requests.tsv'
 m.write_text('a\t0/1,1/8\nb\t1/8,1/4\n')
 source=d/'ordinary-avc3.mp4'
 subprocess.run(['ffmpeg','-nostdin','-hide_banner','-v','error','-i',str(public),' -map'.strip(),'0:v:0','-c','copy','-tag:v','avc3',str(source)],capture_output=True,check=True)
 q=subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_tag_string','-of','csv=p=0',str(source)],check=True,capture_output=True)
 assert q.stdout.strip()==b'avc3',q.stdout
 def args(res,clip):return [str(candidate),'batch','--input',str(clip),'--manifest',str(m),'--output-dir',str(res),'--chroma','left']
 bad=d/'ineligible'
 r=subprocess.run(args(bad,source),capture_output=True)
 assert r.returncode==2 and not r.stdout and not bad.exists(),(r.returncode,r.stdout,r.stderr)
 assert json.loads(r.stderr)['error']=='batch_cfr_required',r.stderr
 assert not list(d.glob('.rvl-batch-*'))
 # Keep the real scanner but omit the decoder binary: an ineligible clip must
 # be rejected before any attempt to run a standard worker in strict batch.
 isolated=d/'isolated'; b=isolated/'bin'; b.mkdir(parents=True)
 (isolated/'lib').symlink_to(candidate.parent.parent/'lib',target_is_directory=True)
 shutil.copy2(candidate,b/'rvl-preview')
 shutil.copy2(candidate.parent/'rvl-preview-index',b/'rvl-preview-index')
 err=d/'strict-ineligible'
 q=subprocess.run([str(b/'rvl-preview'),*args(err,source)[1:]],capture_output=True)
 assert q.returncode==2 and not q.stdout and not err.exists(),(q.returncode,q.stdout,q.stderr)
 assert json.loads(q.stderr)['error']=='batch_cfr_required',q.stderr
 assert not list(d.glob('.rvl-batch-*'))
 # Wait for creation of our unique temp stage before cancelling, rather than racing process start.
 m.write_text('a\t0/1,1/3,113/60,103/30,299/60\nb\t113/60,103/30,299/60,98/15\n')
 out=d/'cancelled'
 p=subprocess.Popen(args(out,fixture),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
    end=time.monotonic()+10
    while time.monotonic()<end and not list(d.glob('.rvl-batch-*')) and p.poll() is None:time.sleep(.01)
    assert p.poll() is None and list(d.glob('.rvl-batch-*'))
    p.send_signal(signal.SIGTERM)
    stdout,stderr=p.communicate(timeout=20)
    assert p.returncode==2 and not stdout and json.loads(stderr)['error']=='cancelled',(p.returncode,stdout,stderr)
 finally:
    if p.poll() is None:p.kill();p.wait()
 assert not out.exists() and not list(d.glob('.rvl-batch-*'))
print('unsupported avc3 rejection and in-flight cancellation cleaned the private stage')
