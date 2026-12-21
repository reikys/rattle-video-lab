#!/usr/bin/env python3
"""Paired 12-block dual-output A/B/n. Match independent oracle before counting."""
import argparse,hashlib,itertools,json,os,random,statistics,subprocess,time
from pathlib import Path
import shutil
def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def sync(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally:os.close(fd)
def p95(q):
    u=sorted(q);at=(len(u)-1)*.95;i=int(at)
    return u[i]+(u[min(i+1,len(u)-1)]-u[i])*(at-i)
def parse():
    p=argparse.ArgumentParser()
    p.add_argument('--frozen',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    return p.parse_args()
def main():
    a=parse(); spec=json.loads(a.frozen.read_text())
    a.output.mkdir(parents=True,exist_ok=False)
    shutil.copy2(a.frozen,a.output/'freeze.json')
    for n in ('candidate','candidate_core','candidate_index','native','core','index','ffmpeg','fixture','comparator','manifest','oracle_pixels','oracle_low'):
        z=spec[n]
        if sha(z['path'])!=z['sha256']: raise SystemExit('unverified '+n)
    assert all(sha(p)==digest for p,digest in spec['helper_sha'].items())
    paths={n:spec[n]['path'] for n in ('candidate','candidate_core','candidate_index','native','core','index','ffmpeg','fixture','comparator','manifest','oracle_pixels','oracle_low')}
    for k in ('core','index'):
        if Path(paths['candidate']).with_name('rvl-preview-'+k)!=Path(paths['candidate_'+k]):
            raise SystemExit('mismatched candidate '+k)
    if (Path(paths['native']).with_name('rvl-preview-core')!=Path(paths['core']) or
        Path(paths['native']).with_name('rvl-preview-index')!=Path(paths['index'])):
        raise SystemExit('mismatched core path')
    if spec.get('cpus')!=sorted(os.sched_getaffinity(0)):
        raise SystemExit('unexpected execution CPU mask')
    modes=['candidate','rattle']+spec['ffmpeg_lanes']
    if len(set(modes))!=len(modes) or len(modes) not in (2,3):raise SystemExit('need 1 or 2 frozen eligible controls')
    m=json.loads(Path(paths['manifest']).read_text())
    pts=dict(time_base=m['time_base'],pts=[x['pts'] for x in m['selected']])
    times=','.join(x['request'] if '/' in x['request'] else x['request']+'/1' for x in m['selected'])
    assert m['input_frames']==1440 and len(pts['pts'])==32 and pts['time_base']=='1/12288'
    expected={n:spec[k]['sha256'] for n,k in [('out.1080','oracle_pixels'),('out.540','oracle_low')]}
    rng=random.Random(1220217)
    order=list(itertools.permutations(modes))*(12//(2 if len(modes)==2 else 6))
    assert len(order)==12
    rng.shuffle(order)
    rows=[]
    def pair(block,slot,lane):
        d=a.output/f'{block}-{lane}'
        argv=([paths['candidate' if lane=='candidate' else 'native'],'--input',paths['fixture'],'--times',times,'--output-dir',str(d),'--chroma','center','--parallel','4']
            if lane in ('candidate','rattle') else ['python3','-B',paths['comparator'],'--ffmpeg',paths['ffmpeg'],'--input',
                                    paths['fixture'],'--output',str(d),'--lane',lane])
        if lane=='candidate':
            argv+=['--decode-mode','cfr24']
        with (a.output/f'{d.name}.log').open('xb') as f:
            start=time.monotonic_ns()
            p=subprocess.Popen(argv,stdout=f,stderr=f)
            _,s,u=os.wait4(p.pid,0)
            elapsed=time.monotonic_ns()-start
            p.returncode=os.waitstatus_to_exitcode(s)
        if (p.returncode!=0 or sorted(q.name for q in d.iterdir())!=['out.1080','out.540','pts.json'] or
            any(sha(d/n)!=h for n,h in expected.items()) or json.loads((d/'pts.json').read_text())!=pts):
            raise SystemExit(f'file, output or PTS validation failed for {lane} block {block}')
        if lane=='candidate':
            log=(a.output/f'{d.name}.log').read_text()
            if json.loads(log).get('decode_route')!='cfr24':
                raise SystemExit(f'candidate used a non-cfr route in block {block}')
        q=dict(block=block,slot=slot,lane=lane,wall_ns=elapsed,cpu_s=u.ru_utime+u.ru_stime,max_child_rss_kib=u.ru_maxrss,
               output_sha256=expected,pts=pts)
        with (a.output/'runs.jsonl').open('a') as log:
            print(json.dumps(q),file=log,flush=True)
        rows.append(q)
        shutil.rmtree(d)
        return q
    for slot,n in enumerate(modes):pair(-1,slot,n)
    for block,v in enumerate(order):
        for slot,n in enumerate(v):pair(block,slot,n)
    stat={}
    for n in modes:
        r=[q for q in rows if q['lane']==n and q['block']>=0]
        med=statistics.median(q['wall_ns'] for q in r)/1e9
        stat[n]=dict(median_s=med,p95_s=p95([q['wall_ns'] for q in r])/1e9,output_fps=32/med,
                     cpu_s=statistics.median(q['cpu_s'] for q in r),max_child_rss_kib=statistics.median(q['max_child_rss_kib'] for q in r))
    block_scores={n:{a['block']:a['wall_ns'] for a in rows if a['block']>=0 and a['lane']==n} for n in modes}
    paired={}
    for n in modes[1:]:
        v=[block_scores[n][i]/block_scores['candidate'][i] for i in range(12)]
        boot=sorted(statistics.median(rng.choices(v,k=12)) for _ in range(20000))
        paired[n]=dict(paired_median_ratio=statistics.median(v),ci95=[boot[500],boot[19500]],pair_ratios=v)
    strongest=min(spec['ffmpeg_lanes'],key=lambda n: paired[n]['paired_median_ratio'])
    p=paired[strongest]
    out=dict(label=spec['label'],lanes=stat,strongest=strongest,comparisons=paired,output_verified=True,
             gate=(p['paired_median_ratio']>=1.2 and p['ci95'][0]>1 and stat['candidate']['p95_s']<=stat[strongest]['p95_s']))
    (a.output/'summary.json').write_text(json.dumps(out,indent=2)+'\n');sync(a.output)
    print(json.dumps(out,indent=2),flush=True)
if __name__=='__main__': main()
