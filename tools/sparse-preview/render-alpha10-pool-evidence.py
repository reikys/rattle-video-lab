#!/usr/bin/env python3
"""Private release staging of verified measured evidence only; no guessed numbers."""
import argparse,hashlib,html,json,math,statistics,shutil
from pathlib import Path

def pick(root,name):
    s=json.loads((root/name/'summary.json').read_text())
    obs=[json.loads(x) for x in (root/name/'runs.jsonl').read_text().splitlines()]
    assert s.get('output_verified') and len(obs)==39
    assert len({(v['lane'],v['block']) for v in obs})==39
    assert len({json.dumps((v['output_sha256'],v['pts']),sort_keys=True) for v in obs})==1
    assert sorted({v['lane'] for v in obs})==['parallel22','parallel41','rattle']
    return s,obs

def chart(rows,path):
    x0,x1=181,470
    lo=min(1,min(r['ci'][0] for r in rows));hi=max(r['ci'][1] for r in rows)
    a=math.floor(lo*10)/10;b=math.ceil(hi*10)/10
    step=.1 if (b-a)<=.8 else .2
    if step==.2:b=math.ceil(b/.2)*.2
    X=lambda q:x0+(q-a)/(b-a)*(x1-x0)
    T=lambda x,y,s,n=17,c='#171717',w=400,an='start': f'<text x="{x:.2f}" y="{y}" font-size="{n}" fill="{c}" font-weight="{w}" text-anchor="{an}">{html.escape(s)}</text>'
    L=lambda a,b,c,d,s='#E4E7E5',w=1: f'<line x1="{a:.2f}" y1="{b}" x2="{c:.2f}" y2="{d}" stroke="{s}" stroke-width="{w}"/>'
    body=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 400" role="img" aria-labelledby="title desc">',
          '<title id="title">Alpha.10 against bounded parallel FFmpeg 9.1</title>',
          '<desc id="desc">Exact 1080p and 540p preview output. Each row shows the paired median speed ratio and its 95 percent interval under four logical CPUs.</desc>',
          '<rect width="500" height="400" fill="white"/><g font-family="system-ui,sans-serif" style="font-variant-numeric:tabular-nums">',
          T(24,43,'Alpha.10 vs. parallel FFmpeg 9.1',24,w=650),
          T(24,72,'Seven times · 1080p + 540p · four logical CPUs',16,'#5E6462'),
          T(24,105,'Paired speed ratio with 95% interval',19,w=600),
          L(X(1),138,X(1),310,'#646B68',1.3),T(X(1),132,'Equal',15,'#5E6462',400,'middle')]
    for i,r in enumerate(rows):
        y=172+i*58
        body += [T(24,y+4,r['title'],17,w=600),T(24,y+25,'Unseen input' if i==0 else 'Known retest',15,'#5E6462'),
                 L(X(r['ci'][0]),y,X(r['ci'][1]),y,'#1F6F5F',3),
                 L(X(r['ci'][0]),y-5,X(r['ci'][0]),y+5,'#1F6F5F',1.2),
                 L(X(r['ci'][1]),y-5,X(r['ci'][1]),y+5,'#1F6F5F',1.2),
                 f'<circle cx="{X(r["ratio"]):.2f}" cy="{y}" r="5" fill="#1F6F5F"/>',
                 T(X(r['ratio']),y-10,f'{r["ratio"]:.2f}×',15,'#1F6F5F',550,'middle')]
    body.append(L(x0,310,x1,310,'#A3AAA6'))
    for j in range(round((b-a)/step)+1):
        t=round(a+j*step,2);body += [L(X(t),310,X(t),317,'#A3AAA6'),T(X(t),336,f'{t:.1f}×',16,'#5E6462',400,'middle')]
    body += [T(24,367,'12 paired blocks per clip; exact pixels and PTS.',16,'#5E6462'),
             T(24,388,'Right of 1.0× favors Rattle.',16,'#5E6462'),'</g></svg>']
    path.write_text('\n'.join(body)+'\n')

def main():
    p=argparse.ArgumentParser()
    for name in ('earlier','final','overlay'):p.add_argument('--'+name,required=True,type=Path)
    a=p.parse_args();a.overlay.mkdir(parents=True,exist_ok=True)
    latest=json.loads((a.final/'holdout/freeze.json').read_text())
    first=json.loads((a.earlier/'holdout/freeze.json').read_text())
    for key in ('native','core','index','ffmpeg','fixture','comparator','manifest','oracle_pixels','oracle_low'):
        assert latest[key]['sha256']==first[key]['sha256'],key
    rows=[]
    for root,n,display in [(a.final,'holdout','Ohio Falls Bridge'),(a.earlier,'train','Jasper railway'),(a.earlier,'leopard','Leopard')]:
        s,obs=pick(root,n)
        settings=s['strongest'];v=s['comparisons'][settings]
        k=s['lanes'][settings];r=s['lanes']['rattle']
        rows.append(dict(title=display,kind=n,settings=settings,ci=v['ci95'],ratio=v['paired_median_ratio'],
          ffmedian=k['median_s'],rmedian=r['median_s'],ffp95=k['p95_s'],rp95=r['p95_s'],
          cpu='%.2f / %.2f'%(k['cpu_s'],r['cpu_s']),rss='%.1f / %.1f'%(k['max_child_rss_kib']/1024,r['max_child_rss_kib']/1024)))
        d=a.overlay/'evidence/pool-alpha10'/n;d.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(root/n/'runs.jsonl',d/'runs.jsonl')
        shutil.copyfile(root/n/'summary.json',d/'summary.json')
        f=json.loads((root/n/'freeze.json').read_text())
        clean={k:f[k]['sha256'] for k in ('archive','native','core','index','ffmpeg','fixture','comparator','manifest','oracle_pixels','oracle_low')}
        (d/'provenance.json').write_text(json.dumps(clean,indent=2)+'\n')
    final_row=rows[0];s_initial,_=pick(a.earlier,'holdout');wrong=[r['title'] for r in rows if r['ci'][0]<=1 or r['ratio']<1.20 or r['rp95']>r['ffp95']]
    (a.overlay/'assets').mkdir(exist_ok=True)
    chart(rows,a.overlay/'assets/pool-alpha10-parallel.svg')
    doc=['# Alpha.10 indexed dual previews: matched parallel comparison','',
         'Seven requested presentation times from one progressive 4K LEFT H.264 MP4. Rattle produces both raw 1080p and 540p I420 plus an exact PTS manifest. All outputs matched the independent oracle. Both programs publish and sync their complete result, and both ran under Linux on four fixed logical CPUs of the same AMD EPYC 7763 machine.',
         '',
         '![Paired speed ratios with 95% intervals against bounded parallel FFmpeg](assets/pool-alpha10-parallel.svg)','',
         '| Clip | Tested reference | FFmpeg median / p95 (s) | Rattle median / p95 (s) | Paired speed ratio (95% CI) | FFmpeg / Rattle CPU median (s) | Max child RSS median (MiB) |',
         '| :-- | :-- | --: | --: | --: | --: | --: |']
    for z in rows:
        doc.append('| {title} | {settings} | {ffmedian:.2f} / {ffp95:.2f} | {rmedian:.2f} / {rp95:.2f} | {ratio:.2f}× ({lo:.2f}–{hi:.2f}) | {cpu} | {rss} |'.format(lo=z['ci'][0],hi=z['ci'][1],**z))
    doc+=['',f'Ohio Falls Bridge was preselected before download and not used to tune the package. It uses the final archive. Train and Leopard are known retests on the same executable and library bytes. The earlier Ohio measurement used that same executable/library triplet, before a documentation-only archive refresh: {s_initial["comparisons"][s_initial["strongest"]]["paired_median_ratio"]:.2f}×.',
      '',
      'The FFmpeg reference is pinned 9.1 (74e4393595cf2b5857f0da925c4e0dd74ea306e5), compiled with NASM/native AVX2 and pthreads. The stronger tested matching configuration per clip is reported. `parallel22` is two simultaneous jobs, two decode threads each. `parallel41` is four one-thread jobs. Both produce the same sequential AREA reductions with correct LEFT siting and same output timebase. Each command uses one filter graph/scale thread, and the compute budget stays four CPUs.',
      '',
      'Wall time starts with program launch and ends when the synced new output is published and the command exits. Each test uses 12 balanced paired blocks plus one warm-up per lane. Intervals are percentile bootstrap intervals of within-block speed ratios. RSS is a maximum child measurement, not peak simultaneous aggregate; times and paired ratios need not divide exactly. Full data includes both references.',
      '',
      'The candidate uses genuine Rattle O3 specialized (unproved) kernels, while H.264 demux/decode uses the bundled FFmpeg libraries. The gain is for this exact task, not a Rattle-only core, all H.264 processing, transcoding, or every FFmpeg invocation.',
      '',
      'Holdout source: Antony-22, [Ohio Falls Bridge 2025g](https://commons.wikimedia.org/wiki/File:Ohio_Falls_Bridge_2025g.webm), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Progressive first 20 seconds normalized using the documented same LEFT, H.264, CFR24 480-frame recipe. The original 4K source reported explicit LEFT and BT.709 limited range; colors were not inferred or relabeled. We distribute no source or derived footage. Known train and leopard clip attribution/recipe are in [the earlier benchmark](BENCHMARK-INDEXED-LEFT.md).',
      '',
      'Reproduce with [the normalization script](tools/sparse-preview/normalize-left-fixture.sh), [parallel FFmpeg comparator](tools/sparse-preview/ffmpeg-dual-parallel.py), and [raw observations](evidence/pool-alpha10/):',
      '',
      '```sh','taskset -c 2-5 python3 tools/sparse-preview/ffmpeg-dual-parallel.py --ffmpeg ./ffmpeg --input fixture.mp4 --output ff --lane parallel41',
      'taskset -c 2-5 ./bin/rvl-preview --input fixture.mp4 --times 21/100,11/5,541/100,46/5,59/5,801/50,92/5 --chroma left --parallel 4 --output-dir rattle-run',
      'cmp ff/out.1080 rattle-run/out.1080 && cmp ff/out.540 rattle-run/out.540','```','']
    if wrong:
        doc.insert(4,'Pass threshold was not met under every tested condition: '+', '.join(wrong)+'.')
    (a.overlay/'BENCHMARK-POOL-ALPHA10.md').write_text('\n'.join(doc))
    (a.overlay/'staging-scope.json').write_text(json.dumps(dict(held=final_row,missed=wrong,archive=latest['archive']['sha256']),indent=2)+'\n')

if __name__=='__main__':main()
