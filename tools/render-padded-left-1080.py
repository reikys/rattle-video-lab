#!/usr/bin/env python3
"""Verify recorded runs, select references, and render editable SVG and Markdown."""
from pathlib import Path
from html import escape
from collections import defaultdict
import json,math,random,statistics as st

root=Path(__file__).resolve().parent.parent
parent=root/'evidence/padded-left-1080'
here=Path(__import__('sys').argv[1]).resolve()
here.mkdir(parents=True,exist_ok=True)
FAMILIES={'rattle','planar41','directy41','ffp4','purec41'}
def load(cache):
    run=parent/cache
    if not (run/'summary.json').is_file(): return None
    s=json.loads((run/'summary.json').read_text())['holdout']
    assert set(s)==FAMILIES
    samples=defaultdict(dict)
    for x in map(json.loads,(run/'runs.jsonl').read_text().splitlines()):
        if type(x['block']) is not int: continue
        b,k=x['block'],x['lane']
        assert x['clip']=='holdout' and x['cache']==cache and x['exact'] and x['frames']==72
        assert k not in samples[b]
        samples[b][k]=x
    assert sorted(samples)==list(range(24)) and all(set(b)==FAMILIES for b in samples.values())
    pages=[x['pre_pages'] for b in samples.values() for x in b.values()]
    if cache=='warm': assert all(v is None for v in pages)
    else: assert all(type(v) is int and v>=0 for v in pages)
    orders=[list(samples[i]) for i in range(24)]
    assert all(orders[i][::-1]==orders[i+1] for i in range(0,24,2))
    rng=random.Random(120732)
    for k in orders[0]:
        records=[b[k] for b in samples.values()]
        wall=sorted(x['wall_s'] for x in records)
        lane=s[k]
        assert lane['wall_s']==st.median(wall) and lane['p95_s']==wall[22]
        assert lane['fps']==72/st.median(wall) and lane['cpu_s']==st.median(x['cpu_s'] for x in records)
        assert lane['peak_child_rss_kib']==max(max(x['rss_per_child_kib']) for x in records)
        if k!='rattle':
            ratios=[b[k]['wall_s']/b['rattle']['wall_s'] for b in samples.values()]
            boot=sorted(st.median(rng.choices(ratios,k=24)) for _ in range(30000))
            assert lane['paired_speed']==st.median(ratios) and lane['ci95']==[boot[750],boot[29249]]
    comparators=[k for k in s if k.startswith(('ff','planar','directy'))]
    ff=min(comparators,key=lambda k:(s[k]['paired_speed'],s[k]['ci95'][0],s[k]['wall_s']))
    fastest=min(comparators,key=lambda k:s[k]['wall_s'])
    return {'cache':cache,'ff_route':ff,'fastest_wall_ff_route':fastest,
            'fastest_wall_ff_ms':s[fastest]['wall_s']*1000,'exact_lanes':len(s),'blocks':24,
            'ff_route_basis':'lowest paired median ratio relative to Rattle',
            'pre_pages_max':(max(pages) if cache=='cold' else None),
            'results':{k:s[k] for k in (ff,'purec41','rattle')}}

all_results=[x for c in ('warm','cold') if (x:=load(c))]
assert all_results and all_results[0]['cache']=='warm'
(here/'selected-exact.json').write_text(json.dumps(all_results,indent=2)+'\n')
labels=lambda k: ('Independent C' if k=='purec41' else 'Rattle O3' if k=='rattle' else 'FFmpeg 9.1 libswscale' if not k.startswith('ff') else 'FFmpeg 9.1 CLI')
d=' '.join(f"{p['cache']} input: "+', '.join(f"{labels(k)}, {v['wall_s']*1000:.1f} milliseconds" for k,v in p['results'].items())+'. ' for p in all_results)
W=480; H=121+159*len(all_results)+66
s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
   '<title id="title">Padded 4K LEFT to one 1080p NV12 output</title>',
   f'<desc id="desc">{escape(d)} Whole-file median wall time. Byte-identical outputs, 24 paired blocks per cache case. Uncertainty is in the adjacent performance table.</desc>',
   f'<rect width="{W}" height="{H}" fill="#fff"/>','<g font-family="Arial, Liberation Sans, sans-serif" style="font-variant-numeric:tabular-nums">']
ink,muted,teal,rule='#171717','#5E6462','#1F6F5F','#E4E7E5'
def tx(x,y,v,sz=16,col=ink,bold=False,anchor='start'):
    s.append(f'<text x="{x:.2f}" y="{y}" font-size="{sz}" fill="{col}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(v)}</text>')
def line(x,y,x2,y2,col=rule,w=1):
    s.append(f'<line x1="{x:.2f}" y1="{y}" x2="{x2:.2f}" y2="{y2}" stroke="{col}" stroke-width="{w}"/>')
tx(25,36,'Padded 4K LEFT → one 1080p file',25,ink,True)
tx(25,63,'3840×2160 raw I420 → 1920×1080 NV12',16,muted)
tx(25,100,'Whole-file median wall time (ms) · lower is better',17,ink,True)
m=1000*max(v['wall_s'] for p in all_results for v in p['results'].values())
step= next(t for t in (25,50,100,200,250,500,1000,2000,5000,10000) if math.ceil(m/t)<=5)
max_tick=math.ceil(m/step)*step
x=lambda ms:25+ms/max_tick*374
for i,p in enumerate(all_results):
    y=135+159*i
    tx(25,y,('Warm input' if p['cache']=='warm' else 'Cold input pages'),18,ink,True)
    line(25,y+9,455,y+9)
    for j,(k,v) in enumerate(p['results'].items()):
        y2=y+30+j*36; val=v['wall_s']*1000; c=teal if k=='rattle' else '#818987'
        tx(25,y2,labels(k),16,ink,k=='rattle')
        s.append(f'<rect x="25" y="{y2+7}" width="{x(val)-25:.2f}" height="6" fill="{c}"/>')
        tx(min(x(val)+8,450),y2+16,f'{val:.1f}',16,teal if k=='rattle' else muted,k=='rattle')
axis=128+159*len(all_results)
line(25,axis,x(max_tick),axis,muted)
for k in range(0,max_tick+1,step):
    line(x(k),axis,x(k),axis+5,muted)
    tx(x(k),axis+22,str(k),16,muted,False,'middle')
tx(25,axis+50,'72 frames · 24 blocks / cache case · exact output bytes',16,muted)
tx(25,axis+72,'4 logical CPUs · AMD EPYC 7763 · no codec',16,muted)
s.extend(['</g>','</svg>'])
s[0]=s[0].replace(f'height="{H}"',f'height="{axis+89}"').replace(f'0 0 {W} {H}',f'0 0 {W} {axis+89}')
s[3]=s[3].replace(f'height="{H}"',f'height="{axis+89}"')
(here/'padded-left-holdout.svg').write_text('\n'.join(s)+'\n')

t=['# Padded 4K LEFT to one 1080p NV12 file','',
   f'![{d} Byte-identical outputs over 24 balanced blocks per cache case.](padded-left-holdout.svg)','',
   'Measured independent holdout: a 72-frame raw input at 3840×2160 (8-bit LEFT I420; Y/U/V strides 4096/2048/2048 bytes), written to one 1920×1080 NV12 file. All lanes used the same four logical CPUs on an AMD EPYC 7763 host. Each cache case has 24 balanced paired blocks and byte-identical 223,948,800-byte outputs. The native Rattle O3 path was built without a formal application proof.','']
for p in all_results:
    cap='Warm input' if p['cache']=='warm' else 'Cold input pages'
    t += [f'## {cap}','',
          '| Implementation | Wall median / p95 (ms) | CPU median (ms) | FPS | Peak child RSS (MiB) | Baseline ÷ Rattle, paired median (95% CI) |',
          '|:--|--:|--:|--:|--:|--:|']
    for k,v in p['results'].items():
        if 'paired_speed' in v:
            lo,hi=v['ci95']
            ratio=f"{v['paired_speed']:.3f}× ({lo:.3f}–{hi:.3f})"
        else: ratio='—'
        suffix=f' (`{k}`)' if k!='rattle' else ''
        t.append(f"| {labels(k)}{suffix} | {1000*v['wall_s']:.1f} / {1000*v['p95_s']:.1f} | {1000*v['cpu_s']:.1f} | {v['fps']:.1f} | {v['peak_child_rss_kib']/1024:.1f} | {ratio} |")
    route=p["ff_route"]; fast=p["fastest_wall_ff_route"]
    t += ['',f"`{route}` is the strongest exact FFmpeg-derived comparator by the lowest paired median ratio. " +
          ('It also had the lowest wall median among those FFmpeg routes.' if route==fast else
           f"The separate lowest FFmpeg median was `{fast}` at {p['fastest_wall_ff_ms']:.1f} ms; the table keeps the conservative paired comparator."),'']
    if p['cache']=='cold':
        t += [f"Maximum resident input pages before any timed lane in the cold cohort: {p['pre_pages_max']}. This describes the input only.",'']
if len(all_results)==1:
    t += ['A completed cold-input result was not included; no claim is made about cold performance.','']
t += ['The FFmpeg-derived route uses pinned optimized FFmpeg 9.1 libswscale; the optimized C comparator is independent of libswscale. In both recorded conditions the C/Rattle interval crosses 1×, so the medians alone do not establish a speed advantage between those paths. All ratios are paired per block, not quotients of the displayed medians. Intervals use 30,000 paired bootstrap resamples. p95 is descriptive. FPS is 72 ÷ wall median. RSS is the largest individual child peak, not aggregate memory.','',
      'The read-to-durable-output boundary excludes source decoding, encoding, muxing and input preparation. The cold condition refers to verified input-page eviction, not an empty cache everywhere or a cold disk guarantee. Do not infer a general cold-cache or p95 performance advantage, or a performance win against independent C.','',
      'Footage provenance: [NASA HyspIRI media catalog](https://science.nasa.gov/svs/hyspiri-resources/), PilotStepUp recording, 72 frames beginning at 12 s. This is a distinct recording from the same broader source collection as the development footage, not a cross-camera validation. No NASA media is redistributed or endorsement implied.','']
(here/'PERFORMANCE.md').write_text('\n'.join(t))
print([(p['cache'],p['ff_route'],p['fastest_wall_ff_route'],list(p['results'])) for p in all_results])
