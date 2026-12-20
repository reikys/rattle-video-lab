"""Render only measured Wall-time and actual Rattle/FFmpeg sample bytes."""
import hashlib, html, json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

out=Path(sys.argv[1]); out.mkdir(parents=True,exist_ok=True)
work=Path(sys.argv[2]); work.mkdir(parents=True,exist_ok=True)
ff=Path(sys.argv[3]).resolve(); rattle=Path(sys.argv[4]).resolve()
bench=json.loads(Path(sys.argv[5]).read_text())
wall=[bench["ffmpeg"]["wall_median_s"],bench["rattle_stage0"]["wall_median_s"]]
ink="#171717"; muted="#52605c"; teal="#1f6f5f"; frame="#e4e7e5"
escape=html.escape
def txt(x,y,s,sz=26,fill=ink,weight=400):
    return f'<text x="{x}" y="{y}" font-family="system-ui, sans-serif" font-weight="{weight}" font-size="{sz}" fill="{fill}">{escape(s)}</text>'
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="470" viewBox="0 0 900 470" role="img" aria-label="Stage0 alpha slower than FFmpeg in one measured raw file conversion">',
       '<rect width="900" height="470" rx="14" fill="#ffffff"/>',
       txt(40,56,"Stage0 alpha is slower in this test",38,ink,650),
       txt(40,97,"I420 to NV12 · 48 × 1080p · one CPU core · 12 paired runs",25,muted),
       txt(260,151,"Median seconds per file (lower is better)",24,muted)]
for i in range(5):
    x=260+138*i
    parts += [f'<path d="M{x} 177v190" stroke="{frame}"/>',txt(x-5,402,str(i),24,muted)]
for i,(label,val) in enumerate(zip(("FFmpeg 9.1","Rattle Stage0"),wall)):
    y=195+89*i;x=260+val*138
    parts += [txt(40,y+31,label,25,ink,570),f'<rect x="260" y="{y}" width="{val*138:.2f}" height="42" rx="3" fill="{["#a4aeaa",teal][i]}"/>',txt(x+14,y+31,f"{val:.3f} s",25,ink,660)]
lo,hi=bench["paired_median_bootstrap_95_ci"]; ratio=bench["paired_ffmpeg_over_rattle_median"]
parts += [txt(40,446,f"Rattle speed / FFmpeg: {ratio:.3f}× · paired 95% interval {lo:.3f}–{hi:.3f}×",24,muted),'</svg>']
(out/"alpha-nv12-wall-time.svg").write_text("\n".join(parts))
# Synthetic visibly distinct frame patterns; run the exact shipped alpha and pinned independent comparator.
w,h,n=96,54,12
source=work/"input.yuv"; actual=work/"rattle.nv12"; expected=work/"ffmpeg.nv12"
luma=w*h; ch=luma//4; fb=luma+2*ch
with source.open("xb") as file:
    for t in range(n):
        y=bytes(48+(i*2+j*3+t*6)%175 for j in range(h) for i in range(w))
        u=bytes(70+((i//4+j//5+t//3)%7)*17 for j in range(h//2) for i in range(w//2))
        v=bytes(76+((i//5-j//4+t//2)%7)*16 for j in range(h//2) for i in range(w//2))
        file.write(y+u+v)
ver=subprocess.check_output([ff,"-version"],text=True).splitlines()[0]
assert ver.startswith("ffmpeg version 9.1-74e4393595cf ")
res=json.loads(subprocess.check_output([rattle,"--input",source,"--output",actual,"--width",str(w),"--height",str(h),"--json"]))
assert res["status"]=="ok" and res["frames"]==n
subprocess.run([ff,"-hide_banner","-v","error","-threads","1","-filter_threads","1","-f","rawvideo","-pixel_format","yuv420p","-video_size",f"{w}x{h}","-i",source,"-vf","format=nv12","-c:v","rawvideo","-threads:v","1","-f","rawvideo",expected],check=True)
s=source.read_bytes(); a=actual.read_bytes(); e=expected.read_bytes()
assert a==e and len(a)==n*fb
def rgb(fr,inter):
    y=fr[:luma]; uv=fr[luma:]
    u,v=(uv[::2],uv[1::2]) if inter else (uv[:ch],uv[ch:])
    U,V=(Image.frombytes("L",(w//2,h//2),z).resize((w,h),Image.Resampling.NEAREST) for z in (u,v))
    return Image.merge("YCbCr",(Image.frombytes("L",(w,h),y),U,V)).convert("RGB")
def font(sz,bold=False):
    root=Path("/usr/share/fonts/truetype/dejavu")
    path=root/("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
    return ImageFont.truetype(str(path),sz) if path.exists() else ImageFont.load_default(size=sz)
images=[]
for t in range(n):
    S,A,E=(rgb(raw[t*fb:(t+1)*fb], inter) for raw,inter in ((s,False),(a,True),(e,True)))
    diff=ImageChops.difference(A,E)
    assert not diff.getbbox()
    page=Image.new("RGB",(1280,640),"#10171b"); d=ImageDraw.Draw(page)
    d.text((49,41),"Rattle Video Lab",font=font(42,True),fill="white")
    d.text((50,104),"Actual Linux alpha output · same frame, different chroma layout",font=font(26),fill="#a7ccc2")
    for i,(label,sub,image) in enumerate((("Input · I420","Y | U | V planes",S),("Rattle output · NV12","Y | interleaved U,V",A),("Difference vs FFmpeg","Zero differing output bytes",diff))):
        x=50+i*403
        d.text((x,174),label,font=font(25,True),fill="white")
        d.text((x,216),sub,font=font(22),fill="#a7ccc2")
        page.paste(image.resize((384,216),Image.Resampling.NEAREST),(x,270))
        d.rectangle((x-1,269,x+384,486),outline="#314047",width=2)
    d.text((50,521),f"Frame {t+1:02d} / {n}    ·    96 × 54 synthetic input    ·    official Stage0 (unproved)",font=font(24),fill="white")
    d.text((50,562),"Difference map compares Rattle NV12 to FFmpeg 9.1 NV12, not to compressed source video.",font=font(22),fill="#a7ccc2")
    images.append(page)
images[5].save(out/"alpha-sample-diff.png",optimize=True)
mini=[im.resize((768,384),Image.Resampling.NEAREST) for im in images]
mini[0].save(out/"alpha-real-output.gif",save_all=True,append_images=mini[1:],duration=350,loop=0,optimize=True)
(out/"alpha-visual-evidence.json").write_text(json.dumps({"frames":n,"width":w,"height":h,"mismatched_nv12_bytes_vs_ffmpeg":0,"input_sha256":hashlib.sha256(s).hexdigest(),"output_sha256":hashlib.sha256(a).hexdigest(),"speed_chart_source":str(Path(sys.argv[5]).name)},indent=2)+"\n")
