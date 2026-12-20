"""Render figure and cross-check it against the public evidence rows."""
import csv, json, math, random, statistics as st
from html import escape
from pathlib import Path

root=Path(__file__).resolve().parents[1]
data=json.loads((root/"evidence/plain-nv12-summary.json").read_text())
with (root/"evidence/plain-nv12-runs.csv").open() as f:
    observations=list(csv.DictReader(f))
rows=[]
for clip,label in (("flower","MDN Flower"),("sintel","Sintel trailer")):
    s=data["clips"][clip]; pairs=[]; n=data["paired_rounds_per_clip"]
    for i in range(1,n+1):
        pair=[r for r in observations if r["phase"]=="pair" and r["clip"]==clip and r["round"]==str(i)]
        assert [r["lane"] for r in pair]==(["ffmpeg","rattle"] if i%2 else ["rattle","ffmpeg"])
        assert all(r["output_sha256"]==s["oracle_sha256"] and int(r["raw_file_bytes"])==s["bytes"] for r in pair)
        rows_by_lane={r["lane"]:float(r["wall_s"]) for r in pair}
        pairs.append(rows_by_lane["ffmpeg"]/rows_by_lane["rattle"])
    rnd=random.Random(0x2134)
    boot=sorted(st.median(rnd.choices(pairs,k=n)) for _ in range(20_000))
    m,l,u=st.median(pairs),boot[499],boot[19499]
    assert (m,[l,u])==(s["pair_median_speedup"],s["pair_bootstrap_95"])
    rows.append((label,s,m,l,u))
desc=" ".join(f"{label} {m:.2f} times, paired 95% bootstrap interval {l:.2f} to {u:.2f}." for label,s,m,l,u in rows)
ink,muted,teal,rules="#171717","#5E6462","#1F6F5F","#E4E7E5"
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="460" height="395" viewBox="0 0 460 395" role="img" aria-labelledby="t d">',
     '<title id="t">Plain I420 to NV12 on published Rattle alpha.3</title>',
     f'<desc id="d">{escape(desc)} Each comparison was 24 pairs on one logical CPU. Byte-identical raw outputs, no gamma, range conversion, or codec.</desc>',
     '<rect width="460" height="395" fill="#fff"/>',
     '<g font-family="Arial, Liberation Sans, sans-serif" style="font-variant-numeric:tabular-nums">']
def txt(x,y,label,size=15,c=ink,bold=False,anchor="start"):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{700 if bold else 400}" fill="{c}" text-anchor="{anchor}">{escape(label)}</text>')
def line(x,y,x2,y2,c=rules,stroke=1,dash="none"):
    svg.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{stroke}" stroke-dasharray="{dash}"/>')
lo_title=min(r[2] for r in rows); hi_title=max(r[2] for r in rows)
txt(24,35,f"Plain I420 → NV12: {lo_title:.2f}–{hi_title:.2f}×",24,ink,True)
txt(24,62,"Published Rattle alpha.3 · Linux x86-64-v3",15,muted)
txt(24,99,"Paired FFmpeg ÷ Rattle wall time",18,ink,True)
txt(24,121,"Above 1× favors Rattle · 95% bootstrap intervals",15,muted)
x=lambda k:round(24+(k-.5)/2.5*412,3)
for y,(lab,s,m,l,u) in zip((151,224),rows):
    assert .5 <= l <= m <= u <= 3
    w,h=s["geometry"]
    txt(24,y,lab,17,ink,True)
    txt(24,y+22,f"{w}×{h} · {n} pairs",15,muted)
    txt(436,y+22,f"{m:.2f}× [{l:.2f}, {u:.2f}]",16,teal,True,"end")
    line(x(1),y+30,x(1),y+49,muted,1.2,"3 3")
    line(x(l),y+39,x(u),y+39,teal,2)
    for k in (l,u): line(x(k),y+34,x(k),y+44,teal,1.5)
    svg.append(f'<circle cx="{x(m)}" cy="{y+39}" r="5" fill="{teal}"/>')
line(24,278,436,278)
for v in (.5,1,1.5,2,2.5,3):
    line(x(v),278,x(v),284,muted)
    txt(x(v),303,f"{v:g}×",15,muted,anchor="middle")
line(24,320,436,320)
txt(24,344,"Pinned FFmpeg 9.1 · one CPU · byte-identical",15,muted)
txt(24,367,"120 raw frames per run · no LUT or codec",15,muted)
svg.extend(["</g>","</svg>"])
(root/"assets/plain-i420-nv12.svg").write_text("\n".join(svg)+"\n")
