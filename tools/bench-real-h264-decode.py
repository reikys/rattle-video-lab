"""Real H.264 decoder diagnostic only; never call this Rattle end-to-end speed."""
import csv,hashlib,json,os,statistics as stat,subprocess,time,sys
from pathlib import Path
src=Path(sys.argv[1]).resolve(strict=True)
with src.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()=="0cd83d944a6ca7822b4a8306cecc60a36e859b041f6702c6a1ad9ead78924451"
ff=Path(sys.argv[2]).resolve(strict=True)
assert subprocess.check_output([ff,"-version"],text=True).startswith("ffmpeg version 9.1-74e4393595cf ")
d=Path(sys.argv[3]).resolve();d.mkdir(exist_ok=False)
cpus=sorted(os.sched_getaffinity(0))[:4];assert len(cpus)==4;os.sched_setaffinity(0,set(cpus))
lanes=[("frame",1),("frame",4),("slice",4),("frame+slice",4)]
def cmd(mode,n):return [str(ff),"-hide_banner","-loglevel","error","-nostdin","-threads",str(n),"-thread_type",mode,"-hwaccel","none","-c:v","h264","-i",str(src),"-map","0:v:0","-an","-sn","-dn"]
ref=None
for mode,n in lanes:
    framehash=d/f"{mode}-{n}.framemd5"
    subprocess.run(cmd(mode,n)+["-pix_fmt","yuv420p","-f","framemd5",str(framehash)],check=True)
    data=framehash.read_bytes()
    rows=[r for r in data.splitlines() if r and not r.startswith(b"#")]
    assert len(rows)==150
    if ref is None:ref=rows
    assert rows==ref
def once(mode,n):
    start=time.perf_counter()
    q=subprocess.Popen(cmd(mode,n)+["-f","null","-"],stdout=subprocess.DEVNULL)
    _,x,r=os.wait4(q.pid,0);q.returncode=os.waitstatus_to_exitcode(x);assert not q.returncode
    return time.perf_counter()-start,r.ru_utime+r.ru_stime,r.ru_maxrss
for ln in lanes:once(*ln)
results={ln:[] for ln in lanes}
with (d/"runs.csv").open("w") as file:
    w=csv.writer(file,lineterminator="\n");w.writerow(["round","mode","threads","wall_s","cpu_s","maxrss_kib"])
    for i in range(12):
        k=i%len(lanes);order=lanes[k:]+lanes[:k]
        if (i//len(lanes))%2:order=order[::-1]
        for ln in order:
            p=once(*ln);results[ln].append(p);w.writerow([i+1,*ln,*p])
s={mode+" "+str(n):{"median_wall_ms":1000*stat.median(r[0] for r in results[mode,n]),"p95_wall_ms":1000*max(r[0] for r in results[mode,n]),"median_cpu_ms":1000*stat.median(r[1] for r in results[mode,n]),"maxrss_kib":max(r[2] for r in results[mode,n])} for mode,n in lanes}
out={"source":"https://github.com/mdn/shared-assets/blob/main/videos/flower.mp4","github_blob":"bd91051dc5b10dc351ea06e5430dd335fb1ffb14","codec":"h264","video":"960x540 yuv420p","frames":150,"rounds":12,"logical_cpus":cpus,"pixel_frame_order_pts":"all four lanes agree","scope":"FFmpeg 9.1 decode process to null; not Rattle, encode or file-to-file performance","results":s}
(d/"summary.json").write_text(json.dumps(out,indent=2)+"\n");print(json.dumps(out,indent=2))
