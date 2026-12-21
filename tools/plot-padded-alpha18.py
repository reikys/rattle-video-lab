"""Deterministic evidence chart. Input must be a completed exact formal run."""
import html,json,math,statistics,sys
from pathlib import Path
if len(sys.argv)!=4:raise SystemExit('usage: render-padded18v2.py MAIN_DIR UNUSED_HOLDOUT_DIR OUTPUT_DIR')
D,H,O=map(Path,sys.argv[1:]);O.mkdir(parents=True,exist_ok=True)
f=json.loads((D/'freeze.json').read_text()); h=json.loads((H/'freeze.json').read_text())
s=json.loads((D/'summary.json').read_text())|json.loads((H/'summary.json').read_text())
read=lambda x:[json.loads(q) for q in (x/'runs.jsonl').read_text().splitlines()]
first,second=read(D),read(H);runs=first+second
order=('cloud','rhine','florian','aurora','issview')
labels=dict(zip(order,('Cloud','Rhine','2160p Demo','ISS Aurora','ISS Earth')))
ref_names={'direct_p4':'Partitioned libswscale, pread','direct_map':'Partitioned libswscale, mmap','ff41':'FFmpeg CLI 4+1','ff42':'FFmpeg CLI 4+2'}
assert tuple(s)==order and len(first)==312 and len(second)==52
assert len(f['order'])==len(h['order'])==12 and len(f['configs'])==6 and len(h['configs'])==4
assert f['archive']==h['archive'] and f['installed_worker']==h['installed_worker']
timed=[r for r in runs if isinstance(r['block'],int)]
assert len(timed)==336 and sum(x['exact'] for x in timed)==80640
assert all(x['exact']==240 for x in runs)
plot=[]
for k in order:
 detail=s[k];name=detail['conservative'];ref=detail['refs'][name]
 assert name==min((n for n in ref_names if n in detail['refs']),key=lambda n:detail['refs'][n]['paired_speed'])
 value=ref['paired_speed'];lo,hi=ref['ci95'];assert 0<lo<=value<=hi
 rows={n:{r['block']:r['wall_s'] for r in timed if r['clip']==k and r['lane']==n} for n in [*(n for n in ref_names if n in detail['refs']),'app4']}
 assert all(set(x)==set(range(12)) for x in rows.values())
 assert all(abs(statistics.median(rows[n][i]/rows['app4'][i] for i in range(12))-detail['refs'][n]['paired_speed'])<1e-12 for n in ref_names if n in detail['refs'])
 plot.append((k,name,value,lo,hi))
assert all(value>=1.2 and lo>1 for _,_,value,lo,_ in plot),'Release-chart gate not met'
left=min(1,math.floor(min(lo for k,n,v,lo,hi in plot)*4)/4)
right=max(1.75,math.ceil(max(hi for k,n,v,lo,hi in plot)*4)/4)
step=.25 if right-left<=1.5 else .5
right=math.ceil(right/step)*step
def xpos(n):return 140+(n-left)/(right-left)*345
lines=['<svg xmlns="http://www.w3.org/2000/svg" width="600" height="481" viewBox="0 0 600 481" role="img" aria-labelledby="title description">',
       '<title id="title">Padded 4K to dual NV12: file-to-file speed</title>',
       '<desc id="description">Five exact workload comparisons against the fastest tested reference; see adjacent table for values and controls.</desc>',
       '<rect width="600" height="481" fill="#fff"/>',
       '<g font-family="Arial, Helvetica, sans-serif" font-variant-numeric="tabular-nums" fill="#171717">']
def tx(x,y,t,size=20,weight=400,anchor='start',fill='#171717'):
 lines.append(f'<text x="{x:.2f}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{fill}">{html.escape(t)}</text>')
def line(x,y,x2,y2,stroke='#E4E7E5',width=1,pattern=None):
 d=f' stroke-dasharray="{pattern}"' if pattern else ''
 lines.append(f'<line x1="{x:.2f}" y1="{y}" x2="{x2:.2f}" y2="{y2}" stroke="{stroke}" stroke-width="{width}"{d}/>')
tx(26,39,'Padded 4K to dual NV12',29,600)
tx(26,71,'File-to-file speed vs fastest tested reference',20,400,fill='#5E6462')
line(xpos(1),108,xpos(1),370,'#5e6462',1.6,'4 5')
tx(xpos(1),99,'Parity',20,400,'middle','#5e6462')
for i,(k,n,v,lo,hi) in enumerate(plot):
 y=131+i*55
 tx(26,y+7,labels[k],20)
 line(xpos(lo),y,xpos(hi),y,'#1F6F5F',2)
 for e in (lo,hi):line(xpos(e),y-7,xpos(e),y+7,'#1F6F5F',2)
 lines.append(f'<circle cx="{xpos(v):.2f}" cy="{y}" r="6" fill="#1F6F5F"/>')
 tx(568,y+7,f'{v:.2f}×',21,600,'end')
line(140,370,485,370,'#5e6462',1.25)
ticks=[left+i*step for i in range(1+round((right-left)/step))]
for x in ticks:
 line(xpos(x),370,xpos(x),377,'#5e6462')
 tx(xpos(x),400,f'{x:.2f}×',20,400,'middle')
tx(26,438,'95% paired bootstrap intervals · 12 pairs per clip',20,400,fill='#5E6462')
tx(26,465,'4 logical CPUs · 120 frames per run · outputs synced',20,400,fill='#5E6462')
lines.append('</g></svg>')
(O/'padded18-speed.svg').write_text('\n'.join(lines)+'\n')
table=['| Input | Strongest tested reference | Reference wall | Rattle wall | Paired speed (95% CI) | Rattle p95 | Rattle throughput |','| :--- | :--- | ---: | ---: | ---: | ---: | ---: |']
for k,control,v,lo,hi in plot:
 a,b=(s[k]['stats'][i] for i in ('app4',control))
 table.append(f"| {labels[k]} | {ref_names[control]} | {b['wall_median_s']:.3f} s | {a['wall_median_s']:.3f} s | {v:.2f}× [{lo:.2f}, {hi:.2f}] | {a['wall_p95_s']:.3f} s | {120/a['wall_median_s']:.0f} frames/s |")
(O/'padded18-table.md').write_text('\n'.join(table)+'\n')
print(json.dumps({'archive':f['archive'],'worker':f['installed_worker'],'valid_checks':len(runs),'timed_exact_frames':80640,'speed':[(k,v,lo,hi) for k,n,v,lo,hi in plot]},indent=2))
