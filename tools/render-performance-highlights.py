"""Render an evidence card; never place unlike workloads on the same axis."""
import csv,html,statistics,sys
from pathlib import Path
p=Path(sys.argv[1]); out=Path(sys.argv[2])
d={}
for r in csv.DictReader(p.open()): d.setdefault(r["round"],{})[r["mode"]+" "+r["threads"]]=float(r["wall_s"])
best=statistics.median(v["frame 1"]/v["frame+slice 4"] for v in d.values())
assert len(d)==12
vals=[statistics.median(v[k] for v in d.values())*1000 for k in ("frame 1","frame+slice 4")]
contrast="#edf6fa"; dim="#b2c3cc"; accent="#80e9c6"
def text(x,y,t,n=23,c=contrast,w=400):
 return f'<text x="{x}" y="{y}" fill="{c}" font-family="system-ui,sans-serif" font-size="{n}" font-weight="{w}">{html.escape(t)}</text>'
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="620" viewBox="0 0 1280 620" role="img" aria-label="Rattle Video Lab: separate successful speed controls and exact Rattle output">',
'<rect width="1280" height="620" rx="24" fill="#101a22"/>',
text(50,60,'RATTLE VIDEO LAB     /     PERFORMANCE RESEARCH',24,accent,650),
text(47,134,'Where the gains are',66,contrast,730),
text(50,179,'Two separate workloads. One exact-output Rattle engine under development.',28,dim),
'<rect x="48" y="212" width="576" height="272" rx="16" fill="#192a35" stroke="#3a5661"/>',
'<rect x="656" y="212" width="576" height="272" rx="16" fill="#192a35" stroke="#3a5661"/>',
text(75,252,'01  /  RESIZE KERNEL',24,accent,680),
text(75,366,'8.15×',100,contrast,760),
text(75,416,'Optimized C vs FFmpeg, Apple M4 Max',25,contrast,560),
text(75,451,'2:1 resize kernel only · user-reported',24,dim),
text(684,252,'02  /  REAL H.264 DECODE',24,accent,680),
text(684,366,f'{best:.2f}×',100,contrast,760),
text(684,416,'FFmpeg 9.1 · 4 threads vs 1 thread',25,contrast,560),
text(684,451,f'{vals[0]:.0f} ms → {vals[1]:.0f} ms medians · 12 paired rounds',24,dim),
'<path d="M48 510h1184" stroke="#3a5661"/>',
text(50,552,'RATTLE ALPHA',23,accent,700),
text(274,552,'Exact FFmpeg output at four tested sizes up to 1080p.',27,contrast,570),
text(274,584,'The speed figures above are controls, not Rattle speed claims.',23,dim),'</svg>']
out.write_text("\n".join(svg)+"\n")
