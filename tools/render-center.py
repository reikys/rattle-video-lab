"""Recompute paired CENTER-stage ratios from recorded evidence and render the SVG."""
from pathlib import Path
import collections,sys,json,csv,random,statistics as st
from html import escape
root=Path(__file__).resolve().parents[1]
fields=("clip","lane","phase","rep","slot","ns","user_s","sys_s","rss_kib","frames","output_sha256")
if len(sys.argv)==3:
    dirs=tuple(Path(x) for x in sys.argv[1:])
    assert [(d/"complete").read_text().strip() for d in dirs]==["all 48 pairs exact","all 24 pairs exact"]
    for name in ("runs","selected","summary"):
        values=[json.loads(l) for d in dirs for l in (d/(name+".jsonl")).read_text().splitlines()]
        if name=="runs":
            with (root/"evidence/raw-center/runs.csv").open("w",newline="") as f:
                w=csv.DictWriter(f,fieldnames=fields,lineterminator="\n")
                w.writeheader(); w.writerows(values)
        else:
            (root/"evidence/raw-center"/(name+".json")).write_text(json.dumps(values,indent=2)+"\n")
with (root/"evidence/raw-center/runs.csv").open() as f:
    obs=list(csv.DictReader(f))
summ={s["clip"]:s for s in json.loads((root/"evidence/raw-center/summary.json").read_text())}
selected={s["clip"]:s for s in json.loads((root/"evidence/raw-center/selected.json").read_text())}
rows=[]
for clip,label in (("cloud","Cloud timelapse · holdout"),("low","Low motion · development"),("motion","Higher motion · development")):
    s=summ[clip]; fixed=selected[clip]
    assert s["FF"]["lane"]==fixed["FF"]==min(fixed["pilot_ns"],key=lambda k:st.median(fixed["pilot_ns"][k]))
    paired=collections.defaultdict(list)
    for r in obs:
        if r["phase"]=="pair" and r["clip"]==clip:
            paired[r["rep"]].append(r)
    assert len(paired)==s["pairs"]==24
    groups=collections.defaultdict(list)
    elapsed={"R":[],"F":[]}
    all_hashes=set()
    for pair in paired.values():
        assert [r["slot"] for r in pair]==["0","1"]
        by={r["lane"]:r for r in pair}; a,b=by["R"],by[fixed["FF"]]
        assert a["frames"]==b["frames"]=="24" and a["output_sha256"]==b["output_sha256"]
        all_hashes.add(a["output_sha256"])
        elapsed["R"].append(int(a["ns"])/1e9); elapsed["F"].append(int(b["ns"])/1e9)
        groups[pair[0]["lane"]].append(int(b["ns"])/int(a["ns"]))
    assert len(all_hashes)==1 and sorted(map(len,groups.values()))==[12,12]
    assert s["FF"]["median_s"]==st.median(elapsed["F"]) and s["FF"]["p95_s"]==sorted(elapsed["F"])[22]
    assert s["R"]["median_s"]==st.median(elapsed["R"]) and s["R"]["p95_s"]==sorted(elapsed["R"])[22]
    rng=random.Random(1220)
    boot=sorted(st.median([v for g in groups.values() for v in rng.choices(g,k=len(g))]) for _ in range(10000))
    m=st.median(sum(groups.values(),[])); l,u=boot[250],boot[9749]
    assert m==s["speed"] and [l,u]==s["95pct"]
    rows.append((label,m,l,u))
    print(f"{clip}: exact 24 pairs, paired hashes, medians, p95, 10,000 order-stratified resamples")
desc=" ".join(f"{label}: {m:.2f} times, 95% interval {l:.2f} to {u:.2f}." for label,m,l,u in rows)
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="460" height="459" viewBox="0 0 460 459" role="img" aria-labelledby="t d">',
     '<title id="t">4K to 1080p raw CENTER box resize</title>',
     f'<desc id="d">{escape(desc)} Pinned FFmpeg 9.1 versus Rattle alpha.4 candidate. No codec. One CPU, 24 pairs and byte-exact results per fixture.</desc>',
     '<rect width="460" height="459" fill="#fff"/>','<g font-family="Arial, Liberation Sans, sans-serif" style="font-variant-numeric:tabular-nums">']
ink,muted,teal,rule="#171717","#5E6462","#1F6F5F","#E4E7E5"
def t(x,y,s,z=15,c=ink,b=False,a="start"):
    svg.append(f'<text x="{x}" y="{y}" font-size="{z}" font-weight="{700 if b else 400}" fill="{c}" text-anchor="{a}">{escape(s)}</text>')
def line(x,y,x2,y2,c=rule,stroke=1,dash="none"):
    svg.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{stroke}" stroke-dasharray="{dash}"/>')
t(24,35,"Raw 4K → 1080p: 2.54× on holdout",24,ink,True)
t(24,62,"Rattle alpha.4 candidate · O3, unproved",15,muted)
t(24,99,"Paired FFmpeg ÷ Rattle wall time",18,ink,True)
t(24,121,"Above 1× favors Rattle · 95% bootstrap intervals",15,muted)
x=lambda k:round(24+(k-.5)/3*412,3)
for i,(label,m,l,u) in enumerate(rows):
    assert .5<=l<=m<=u<=3.5
    y=(151,222,293)[i]; c=teal if i==0 else muted
    t(24,y,label,17,ink,i==0)
    t(24,y+22,"24 pairs",15,muted)
    t(436,y+22,f"{m:.2f}× [{l:.2f}, {u:.2f}]",16,c,i==0,"end")
    line(x(1),y+30,x(1),y+49,muted,1.2,"3 3")
    line(x(l),y+39,x(u),y+39,c,2)
    for k in (l,u): line(x(k),y+34,x(k),y+44,c,1.5)
    svg.append(f'<circle cx="{x(m)}" cy="{y+39}" r="5" fill="{c}"/>')
line(24,351,436,351)
for v in (.5,1,1.5,2,2.5,3,3.5):
    line(x(v),351,x(v),357,muted)
    t(x(v),376,f"{v:g}×",15,muted,a="middle")
line(24,391,436,391)
t(24,414,"24 frames per run · one CPU · byte-identical",15,muted)
t(24,437,"Pinned FFmpeg 9.1 · raw CENTER I420 · no codec",15,muted)
svg.extend(["</g>","</svg>"])
(root/"assets/raw-center-box.svg").write_text("\n".join(svg)+"\n")
