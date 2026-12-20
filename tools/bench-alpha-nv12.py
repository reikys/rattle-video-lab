import csv, hashlib, json, math, os, random, statistics as st, subprocess, sys, time
from pathlib import Path
d=Path(sys.argv[1]).resolve();d.mkdir(exist_ok=False)
ff=Path(sys.argv[2]).resolve(strict=True)
rvl=Path(sys.argv[3]).resolve(strict=True)
assert subprocess.check_output([rvl,"--version"],text=True).strip()=="Rattle Video Lab v0.1.0-alpha.1"
assert subprocess.check_output([ff,"-version"],text=True).startswith("ffmpeg version 9.1-74e4393595cf ")
w,h,frames,pairs=1920,1080,48,12
y=w*h;c=y//4;n=y+2*c
rng=random.Random(1220); src=d/"test.yuv"; out=d/"output.nv12"; want=hashlib.sha256()
with src.open("xb") as f:
    for _ in range(frames):
        frame=rng.randbytes(n);f.write(frame)
        uv=bytearray(2*c);uv[::2]=frame[y:y+c];uv[1::2]=frame[y+c:]
        want.update(frame[:y]);want.update(uv)
with src.open("rb") as f: input_sha=hashlib.file_digest(f,"sha256").hexdigest()
cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu})
base=[str(ff),"-hide_banner","-nostdin","-loglevel","error","-n","-filter_threads","1","-threads","1","-f","rawvideo","-pixel_format","yuv420p","-video_size",f"{w}x{h}","-i",str(src)]
tail=["-c:v","rawvideo","-threads:v","1","-f","rawvideo",str(out)]
cmd={"ff-format":base+["-vf","format=nv12"]+tail,"ff-pixfmt":base+["-pix_fmt","nv12"]+tail,"rattle-stage0":[str(rvl),"--input",str(src),"--output",str(out),"--width",str(w),"--height",str(h),"--json"]}
def run(lane,pair):
    with (d/"last-command.txt").open("wb") as log:
        start=time.perf_counter_ns()
        p=subprocess.Popen(cmd[lane],stdin=subprocess.DEVNULL,stdout=log,stderr=log)
        _,status,ru=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(status)
        wall=(time.perf_counter_ns()-start)/1e9
    if p.returncode: raise RuntimeError(f"{lane} exit {p.returncode}; inspect {d}/last-command.txt")
    if lane=="rattle-stage0":
        j=json.loads((d/"last-command.txt").read_text());assert j["status"]=="ok" and j["frames"]==frames
    assert out.stat().st_size==frames*n
    with out.open("rb") as f: actual=hashlib.file_digest(f,"sha256").hexdigest()
    assert actual==want.hexdigest();out.unlink()
    return [pair,lane,wall,ru.ru_utime+ru.ru_stime,ru.ru_maxrss,frames,frames/wall,frames*n/wall,actual]
with (d/"runs.csv").open("w",newline="") as f:
    wr=csv.writer(f);wr.writerow(["pair","lane","wall_s","cpu_s","linux_wait4_maxrss_kib","frames","fps","output_Bps","sha256"])
    routes=("ff-format","ff-pixfmt")
    for lane in (*routes,"rattle-stage0"):wr.writerow(run(lane,"warmup"))
    pilots={k:[] for k in routes}
    for i in range(3):
        for lane in routes[::1 if i%2==0 else -1]:
            r=run(lane,"selection");pilots[lane].append(r[2]);wr.writerow(r)
    baseline=min(pilots,key=lambda lane:st.median(pilots[lane]))
    measurements={baseline:[],"rattle-stage0":[]}
    for i in range(pairs):
        order=(baseline,"rattle-stage0")
        for lane in order[::1 if i%2==0 else -1]:
            r=run(lane,i+1);wr.writerow(r);measurements[lane].append(r)
        f.flush()
def stats(lane):
    rows=measurements[lane];t=[r[2] for r in rows]
    return {"wall_median_s":st.median(t),"wall_p95_s":sorted(t)[math.ceil(.95*len(t))-1],"wall_variance_s2":st.variance(t),"cpu_median_s":st.median(r[3] for r in rows),"max_wait4_rss_kib":max(r[4] for r in rows),"fps_median":st.median(r[6] for r in rows),"output_MBps_median":st.median(r[7] for r in rows)/1e6}
ratios=[a[2]/b[2] for a,b in zip(measurements[baseline],measurements["rattle-stage0"])]
rng=random.Random(1221);s=sorted(st.median(rng.choices(ratios,k=pairs)) for _ in range(20000))
data={"workload":"48 packed I420 1080p frames to NV12, warm file read to file write and close","cpu":cpu,
"cpu_model":next((l.split(":",1)[1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
"pairs":pairs,"input_sha256":input_sha,"output_sha256":want.hexdigest(),"ffmpeg_lane":baseline,"route_trial_seconds":pilots,
"ffmpeg":stats(baseline),"rattle_stage0":stats("rattle-stage0"),"paired_ffmpeg_over_rattle_median":st.median(ratios),
"paired_median_bootstrap_95_ci":[s[500],s[19500]],
"limits":"Synthetic warm Stage0. No codec, O3, fsync, multicore, holdout, or final acceptance. Linux wait4 max RSS is not simultaneous total group RSS."}
(d/"summary.json").write_text(json.dumps(data,indent=2)+"\n");print(json.dumps(data,indent=2))
