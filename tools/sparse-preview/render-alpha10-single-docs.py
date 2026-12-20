import argparse,html,json,math,shutil
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('fresh','seen','out'):p.add_argument('--'+n,required=True,type=Path)
a=p.parse_args()
out=a.out
rows=[]
for name,label,r in [('staircase','Staircase Falls',a.fresh),('ohio','Ohio Falls Bridge',a.seen)]:
    use=out/'evidence/pool-alpha10-single'/name;use.mkdir(parents=True,exist_ok=True)
    s=json.loads((r/'summary.json').read_text());assert s['gate'] and s['output_verified']
    obs=[json.loads(x) for x in (r/'runs.jsonl').read_text().splitlines()]
    assert len(obs)==len({(x['block'],x['lane']) for x in obs})==39
    assert len({json.dumps([x['pts'],x['output_sha256']],sort_keys=True) for x in obs})==1
    for f in ('summary.json','runs.jsonl'):shutil.copyfile(r/f,use/f)
    freeze=json.loads((r/'freeze.json').read_text())
    (use/'provenance.json').write_text(json.dumps({n:freeze[n]['sha256'] for n in ('native','core','ffmpeg','fixture','comparator','manifest','oracle_pixels')},indent=2)+'\n')
    reference=s['strongest'];a0=s['lanes']['rattle'];b=s['lanes'][reference];v=s['comparisons'][reference]
    rows.append((label,a0,b,v,reference))
maxv=max(r[3]['ci95'][1] for r in rows)
high=math.ceil(maxv*10)/10
x=lambda v:183+(v-1)/(high-1)*285
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 320" role="img" aria-labelledby="title desc">',
     '<title id="title">Alpha.10 1080p-only previews versus parallel FFmpeg 9.1</title>',
     '<desc id="desc">Paired relative speed for two clips with identical pixels and timestamps. The Staircase Falls clip is an unseen input.</desc>',
     '<rect width="500" height="320" fill="white"/>','<g font-family="system-ui, sans-serif" style="font-variant-numeric:tabular-nums">']
def T(x,y,t,n=17,c='#171717',w=400,an='start'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{n}" fill="{c}" font-weight="{w}" text-anchor="{an}">{html.escape(t)}</text>')
def L(x,y,u,v,c='#E4E7E5',w=1):
    svg.append(f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{c}" stroke-width="{w}"/>')
T(24,43,'1080p-only indexed previews',26,w=650)
T(24,73,'Alpha.10 vs. parallel FFmpeg 9.1 · same four CPUs',16,'#5E6462')
T(24,105,'Paired speed ratio with 95% interval',19,w=600)
L(x(1),142,x(1),245,'#666',1.2);T(x(1),134,'Equal',16,'#5E6462',400,'middle')
for i,(name,_,__,v,____) in enumerate(rows):
    q=v['paired_median_ratio'];lo,hi=v['ci95'];y=169+55*i
    assert 1<lo<=q<=hi
    T(24,y+5,name,17,w=600)
    T(24,y+24,'Unseen input' if i==0 else 'Known retest',16,'#5E6462')
    L(x(lo),y,x(hi),y,'#1F6F5F',3);L(x(lo),y-5,x(lo),y+5,'#1F6F5F',1.4);L(x(hi),y-5,x(hi),y+5,'#1F6F5F',1.4)
    svg.append(f'<circle cx="{x(q)}" cy="{y}" r="5" fill="#1F6F5F"/>')
    T(x(q),y-10,f'{q:.2f}×',16,'#1F6F5F',600,'middle')
L(x(1),245,x(high),245,'#A3AAA6')
for i in range(round((high-1)*10)+1):
    q=1+i/10;L(x(q),245,x(q),251,'#A3AAA6');T(x(q),273,f'{q:.1f}×',16,'#5E6462',400,'middle')
T(24,303,'12 paired blocks per clip · exact 1080p pixels and PTS.',16,'#5E6462')
svg.append('</g></svg>')
(out/'assets/pool-alpha10-single.svg').write_text('\n'.join(svg)+'\n')
h=['# Alpha.10 single 1080p indexed previews','',
   'Separate from the [dual-output speed study](BENCHMARK-POOL-ALPHA10.md). This uses the'
   ' same released alpha.10 binary on seven requested times from progressive 4K LEFT H.264 MP4,'
   ' but requests `--parallel 4 --outputs 1080`. No 540p output is computed or written in either lane.'
   ' All 39 observations per clip matched the independent 1080p pixel and PTS oracle.', '',
   '![Paired speed ratios for 1080p-only matching work](assets/pool-alpha10-single.svg)','',
   '| Clip | Bounded reference | FFmpeg median / p95 (s) | Rattle median / p95 (s) | Paired speed ratio (95% CI) |',
   '| :-- | :-- | --: | --: | --: |']
for label,r,b,v,ref in rows:
    lo,hi=v['ci95']
    h.append(f"| {label} | {ref} | {b['median_s']:.2f} / {b['p95_s']:.2f} | {r['median_s']:.2f} / {r['p95_s']:.2f} | {v['paired_median_ratio']:.2f}× ({lo:.2f}–{hi:.2f}) |")
h+=['','The equal-budget Linux retest uses the same four logical AMD EPYC 7763 CPUs, pinned '
 'FFmpeg 9.1 native assembly and the two bounded parallel single-output controls '
 '`parallel22` and `parallel41`. The table uses the more conservative paired speed ratio, '
 'not the most favorable setting; 12 balanced blocks with exact PTS and percentile bootstrap intervals. '
 'The interval compares the within-block ratios, not rounded absolute times.',
 '',
 'Staircase Falls was frozen before download and not used to tune alpha.10. Source: '
 'G. Edward Johnson, [Staircase Falls timelapse](https://commons.wikimedia.org/wiki/File:Staircase_Falls_timelapse_Yosemite_CA_2023-07-13_07-23-07_1.webm), '
 '[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Actual VP9 metadata was explicit LEFT, BT.709 limited; '
 'the first 20 seconds were normalized to the same 24 fps closed-IDR progressive 4K H.264 protocol. '
 'Original and derived media are not distributed. Ohio was already used in the dual benchmark and is a known retest.',
 '',
 'Replay with the [same normalization](tools/sparse-preview/normalize-left-fixture.sh), '
 '[one-output FFmpeg control](tools/sparse-preview/ffmpeg-single-output-parallel.py), '
 'and [paired observations and hash provenance](evidence/pool-alpha10-single/).','',
 '```sh','taskset -c 2-5 python3 tools/sparse-preview/ffmpeg-single-output-parallel.py --ffmpeg ./ffmpeg --input fixture.mp4 --output ff-1080 --lane parallel41',
 'taskset -c 2-5 ./bin/rvl-preview --input fixture.mp4 --times 21/100,11/5,541/100,46/5,59/5,801/50,92/5 --chroma left --parallel 4 --outputs 1080 --output-dir rattle-1080',
 'cmp ff-1080/out.1080 rattle-1080/out.1080',
 'python3 -c \'import json; assert json.load(open("ff-1080/pts.json")) == json.load(open("rattle-1080/pts.json"))\'',
 '```','',
 'This validates a different fixed workload using the existing alpha.10 package. It does not establish speed for arbitrary compressed-video processing, reencoding, other formats, or other operating systems.','']
(out/'BENCHMARK-POOL-ALPHA10-SINGLE.md').write_text('\n'.join(h))
