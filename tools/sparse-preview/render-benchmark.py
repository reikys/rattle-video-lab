"""Draw speed ratios from the sealed archive's paired results (no invented data)."""
import argparse,json,math
from pathlib import Path
from xml.sax.saxutils import escape

P={"fg":"#171717","sub":"#5E6462","teal":"#1F6F5F","grid":"#E4E7E5"}
def v(v):return str(round(v,3))
def txt(x,y,line,sz=20,weight=400,color="fg",anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="{sz}" font-weight="{weight}" '
            f'fill="{P[color]}" text-anchor="{anchor}">{escape(line)}</text>')
def line(x1,y1,x2,y2,color,width=1,dash=""):
    return (f'<line x1="{v(x1)}" y1="{y1}" x2="{v(x2)}" y2="{y2}" '
            f'stroke="{P[color]}" stroke-width="{width}" {dash}/>')
def draw(files):
    labels=("ISS Earth observations","Kīlauea lava lake")
    data=[]
    for n,f in zip(labels,files):
        r=json.loads(Path(f).read_text())
        assert r['paired_blocks']==12 and r['file_output_verified']
        keys=sorted(r['comparisons'],key=lambda k:r['lanes'][k]['wall_median_s'])
        k=keys[0]; z=r['comparisons'][k]
        low,high=z['ci95'];m=z['paired_speedup']
        assert 0<low<=m<=high and 1<low
        data.append((n,m,low,high,r['lanes']['rattle']['wall_median_s'],r['lanes'][k]['wall_median_s']))
    max_axis=max(1.8,math.ceil(max(i[3] for i in data)*10)/10)
    min_axis=.8
    x0,x1=54,751
    def scale(q):return x0+(q-min_axis)*(x1-x0)/(max_axis-min_axis)
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 495" role="img" aria-labelledby="title desc">',
         '<title id="title">Sparse 4K preview speed against FFmpeg</title>',
         '<desc id="desc">Two paired workflows, with 95 percent bootstrap intervals and reference parity at one.</desc>',
         '<rect width="920" height="495" fill="#fff"/>',
         '<g font-family="Arial, Helvetica, Liberation Sans, sans-serif" style="font-variant-numeric:tabular-nums">',
         txt(54,53,"Sparse 4K preview: Rattle vs FFmpeg 9.1 CLI",34,600),
         txt(54,88,"Seven requested frame times · exact 1080p/540p output · four logical CPUs",20,color="sub"),
         txt(54,121,"Paired wall-time speedup (higher is better)",21,600)]
    for tick in range(8,round(max_axis*10)+1,2):
        x=scale(tick/10)
        for y in (218,339):svg.append(line(x,y-17,x,y+17,"grid",1))
        svg.append(txt(v(x),420,f'{tick/10:.1f}×',18,color="sub",anchor="middle"))
    for y in (218,339):svg.append(line(scale(1),y-19,scale(1),y+19,"sub",1.6,'stroke-dasharray="4 5"'))
    for y,(label,m,lo,hi,rattle,ffmpeg) in zip([218,339],data):
        svg.extend([txt(54,y-31,label,24,600),
                    line(scale(lo),y,scale(hi),y,"teal",4),
                    line(scale(lo),y-9,scale(lo),y+9,"teal",2),
                    line(scale(hi),y-9,scale(hi),y+9,"teal",2),
                    f'<circle cx="{v(scale(m))}" cy="{y}" r="8" fill="{P["teal"]}"/>',
                    txt(790,y+6,f'{m:.2f}×',24,600,color="teal"),
                    txt(54,y+43,f'Median: {rattle:.2f} s Rattle · {ffmpeg:.2f} s FFmpeg',18,color="sub")])
    svg.extend([txt(54,460,"95% paired bootstrap intervals · 12 blocks per clip · equal output bytes and timestamps",18,color="sub"),
                '</g></svg>'])
    return '\n'.join(svg)+'\n'

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('iss_earth');p.add_argument('kilauea_lake');p.add_argument('output')
    a=p.parse_args()
    Path(a.output).write_text(draw([a.iss_earth,a.kilauea_lake]))
