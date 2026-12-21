import json,os,subprocess,sys,tempfile
from pathlib import Path
exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix='rvl-cli-contract-') as tmp:
 d=Path(tmp); m=d/'manifest.tsv'; i=d/'source.mp4'; o=d/'out'
 def run(*args):return subprocess.run([str(exe),'batch',*args],capture_output=True,text=True)
 def opts():return ['--manifest',str(m),'--input',str(i),'--output-dir',str(o),'--chroma','left']
 def fail(code):
  r=run(*opts())
  assert r.returncode==2,(r.returncode,r.stdout,r.stderr)
  assert not r.stdout, r.stdout
  out=json.loads(r.stderr)
  assert out=={'ok':False,'error':code},out
 h=run('--help')
 assert h.returncode==0 and '--manifest' in h.stdout,h.stderr
 m.write_text('../a\t1\n')
 fail('batch_manifest')
 assert not o.exists()
 m.write_text('a\t1/25\nb\t1/26\n')
 fail('batch_cfr_alias')
 assert not o.exists()
 m.write_text('a\t0/1\nb\t1/1\n')
 o.symlink_to(d/'never-created')
 fail('output_exists')
 assert o.is_symlink()
 o.unlink()
 fail('input_file')
 assert not o.exists()
 assert sorted(x.name for x in d.iterdir())==['manifest.tsv']
print('batch CLI rejects invalid inputs without output side effects')
