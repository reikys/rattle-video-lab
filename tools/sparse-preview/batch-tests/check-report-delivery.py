import json,os,subprocess,sys,tempfile
from pathlib import Path
candidate,source=(Path(s).resolve() for s in sys.argv[1:3])
with tempfile.TemporaryDirectory(prefix='rvl-batch-report-') as where:
 d=Path(where); m=d/'m.tsv'; dest=d/'out'
 m.write_text('a\t0/1,1/8\nb\t1/8,1/4\n')
 argv=[str(candidate),'batch','--input',str(source),'--manifest',str(m),'--output-dir',str(dest),'--chroma','left']
 fd,w=os.pipe();os.close(fd)
 try:r=subprocess.run(argv,stdout=w,stderr=subprocess.PIPE)
 finally:os.close(w)
 assert r.returncode==3 and json.loads(r.stderr)==dict(ok=False,error='report_delivery',output_committed=True),r
 assert (dest/'a/out.1080').stat().st_size==6220800 and (dest/'b/out.1080').stat().st_size==6220800
 retry=subprocess.run(argv,capture_output=True)
 assert retry.returncode==2 and json.loads(retry.stderr)==dict(ok=False,error='output_exists')
 assert not list(d.glob('.rvl-batch-*'))
print('Closed report pipe preserves both committed output folders; retry does not overwrite')
