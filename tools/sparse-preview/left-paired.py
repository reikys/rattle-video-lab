"""Exact private guarded archive reproduction, same fixed native fixtures."""
from fractions import Fraction
from pathlib import Path
import argparse,hashlib,itertools,json,os,random,shutil,statistics as st,subprocess as sp,sys,time
from targets import REQUESTS_REAL

def digest(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def p95(v):
    z=sorted(v); i=(len(z)-1)*.95; lo=int(i)
    return z[lo]+(z[min(lo+1,len(z)-1)]-z[lo])*(i-lo)
def counts(z):
    return {'wall_median_s':st.median(r['ns']/1e9 for r in z),
            'wall_p95_s':p95([r['ns']/1e9 for r in z]),
            'cpu_median_s':st.median(r['cpu_s'] for r in z),
            'max_child_rss_median_kib':st.median(r['maxrss_kib'] for r in z)}
def bootstrap(v,rng):
    b=sorted(st.median(rng.choices(v,k=len(v))) for _ in range(20000))
    return [b[500],b[19500]]

def run(args):
    frozen=json.loads(Path(args.freeze).read_text())
    for role in ('ffmpeg','ffprobe','package'):
        assert digest(getattr(args,role))==frozen['sha256'][role],(role,'hash mismatch')
    root=Path(args.output); root.mkdir(parents=True,exist_ok=False)
    oracle=Path(args.oracle); manifest=json.loads((oracle/'manifest.json').read_text())
    targets=[Fraction(r['request']) for r in manifest['selected']]
    assert targets==list(REQUESTS_REAL)
    expected_pts={'time_base':manifest['time_base'],'pts':[r['pts'] for r in manifest['selected']]}
    expected_sha=[x.split()[0] for x in (oracle/'SHA256SUMS').read_text().splitlines()][1:]
    cases={'rattle':{'lane':'guarded','decoders':3,'sws':2,'graph':1}}
    refs=frozen['cli_references']; assert 1<=len(refs)<=2
    for r in refs:
        assert r['name'] not in cases and r['lane'] in ('full','grouped','each','multi')
        assert 1<=r['decoders']<=4 and 1<=r['sws']<=4 and 1<=r['graph']<=4
        cases[r['name']]=r
    seq=tuple(cases)
    if len(seq)==2: order=list(itertools.permutations(seq))*6
    else:order=list(itertools.permutations(seq))*2
    rng=random.Random(122042); rng.shuffle(order)
    rows=[]
    def lane(name,flag,block,slot):
        q=cases[name];work=root/f'trial.{name}.{flag}.{block}'
        params=[sys.executable,'-B',str(Path(__file__).with_name('left-paired-lane.py')),
           '--input',args.input,'--output',str(work),'--ffmpeg',args.ffmpeg,'--ffprobe',args.ffprobe,'--package',args.package,
           '--lane',q['lane'],'--decoders',str(q['decoders']),'--sws',str(q['sws']),'--graph',str(q['graph'])]
        with (root/f'{work.name}.log').open('wb') as err:
            start=time.monotonic_ns()
            p=sp.Popen(params,stdout=err,stderr=err)
            _,status,usage=os.wait4(p.pid,0)
            stop=time.monotonic_ns()
            p.returncode=os.waitstatus_to_exitcode(status)
        if p.returncode:raise RuntimeError('exact lane failed: '+name)
        assert json.loads((work/'pts.json').read_text())==expected_pts
        assert [digest(work/i) for i in ('out.1080','out.540')]==expected_sha
        shutil.rmtree(work)
        row={'lane':name,'phase':flag,'block':block,'slot':slot,'ns':stop-start,
             'cpu_s':usage.ru_utime+usage.ru_stime,'maxrss_kib':usage.ru_maxrss,'pts':expected_pts,'sha256':expected_sha}
        rows.append(row)
        with (root/'runs.jsonl').open('a') as f:print(json.dumps(row),file=f,flush=True)
    for slot,name in enumerate(seq):lane(name,'warm',0,slot)
    for block,permutation in enumerate(order):
        for slot,name in enumerate(permutation):lane(name,'pair',block,slot)
    table={}
    for name in seq:
        z=[r for r in rows if r['lane']==name and r['phase']=='pair']
        assert len(z)==12
        table[name]=counts(z)
    out={'scope':'exact mixed archive; preregistered independent LEFT camera fixture','file_output_verified':True,'paired_blocks':12,
         'lanes':table,'comparisons':{}}
    baseline_ns={r['block']:r['ns'] for r in rows if r['lane']=='rattle' and r['phase']=='pair'}
    for name in seq[1:]:
        v=[r['ns']/baseline_ns[r['block']] for r in rows if r['lane']==name and r['phase']=='pair']
        speed=st.median(v); ci=bootstrap(v,rng)
        out['comparisons'][name]={'paired_speedup':speed,'ci95':ci,'screen_gate':speed>=1.20 and ci[0]>1}
    (root/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for a in ('freeze','input','oracle','output','ffmpeg','ffprobe','package'):p.add_argument('--'+a,required=True)
    run(p.parse_args())
