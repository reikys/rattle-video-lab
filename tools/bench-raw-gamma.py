#!/usr/bin/env python3
"""Remeasure the raw file-to-file luma gamma 0.8 + NV12 comparison on Linux."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import random
import shutil
import statistics as st
import subprocess
import tempfile
import time

CLIPS = {
    "sintel": (854, 480, "bt709",
               "b670602fa00934ca27c4351bb0efe7ea7a07fae57284e44226025eeed7c51254",
               "e4d32ade83fdc020c2a4628a386cd5d00344de06a59e61a4770f217d822c53b5",
               "ca6b9cb45dd7bbba7776e875ce2ae714f45628351aa5fad58629d74c8bd1ebba"),
    "flower": (960, 540, "smpte170m",
               "0cd83d944a6ca7822b4a8306cecc60a36e859b041f6702c6a1ad9ead78924451",
               "9a3cfb53c05e67fdc138863b913fc48be3c7d96f5b432f1e5806f1e2ba1e778f",
               "34ff75bd1c6016bc17baf5b23a81a863e91fac954357c36671d5aa52d5b836ad"),
}
LUT_HASH = "42dbade51fac5e7b8e03f146882486f4cd7463c99c502677df12bdf4f16fe74b"
FIXED_REV = "74e4393595cf"

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def binary(value):
    executable = shutil.which(value)
    if executable is None:
        raise ValueError(f"Not executable: {value}")
    return Path(executable).resolve()

def require(test, message):
    if not test:
        raise ValueError(message)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("clip", choices=CLIPS)
    p.add_argument("--media", required=True, type=Path, help="locally downloaded original MP4")
    p.add_argument("--ffmpeg", required=True, help="path/name of an optimized FFmpeg 9.1 executable")
    p.add_argument("--rattle", required=True, help="path/name of the packaged CLI; keep native core beside it")
    p.add_argument("--cpu", type=int, help="one available logical CPU; otherwise first allowed")
    p.add_argument("--out", required=True, type=Path, help="new results directory on benchmark filesystem")
    p.add_argument("--allow-compatible-ffmpeg", action="store_true",
                   help="allow 9.1 without the pinned version stamp; keep exact byte checks")
    p.add_argument("--smoke", action="store_true", help="check one frame per lane; write no timings")
    a = p.parse_args()

    w, h, colour, media_hash, source_hash, output_hash = CLIPS[a.clip]
    frames, pairs = (1, 0) if a.smoke else (120, 24)
    ff, rattle = binary(a.ffmpeg), binary(a.rattle)
    core = rattle.with_name("rvl-native-core")
    require(core.is_file(), "Keep rvl-native-core next to the Rattle CLI.")
    media = a.media.resolve(strict=True)
    require(digest(media) == media_hash, f"{a.clip}: downloaded MP4 SHA-256 mismatch.")
    ffver = subprocess.check_output([ff, "-version"], text=True).splitlines()[0]
    require(ffver.startswith("ffmpeg version 9.1"), "FFmpeg 9.1 is required.")
    pinned = ffver.startswith(f"ffmpeg version 9.1-{FIXED_REV} ")
    require(pinned or a.allow_compatible_ffmpeg, "Use the pinned FFmpeg 9.1 commit or explicitly allow compatible 9.1.")
    rver = subprocess.check_output([rattle, "--version"], text=True).strip()
    allowed = sorted(os.sched_getaffinity(0))
    cpu = allowed[0] if a.cpu is None else a.cpu
    require(cpu in allowed, f"CPU {cpu} is not available; allowed: {allowed}.")
    os.sched_setaffinity(0, {cpu})
    out = a.out.resolve()
    out.mkdir()
    with tempfile.TemporaryDirectory(dir=out, prefix="work-") as tmp:
        d = Path(tmp)
        source, lut, result, report, err = (d / name for name in
                                               ("input.i420", "gamma08.lut", "output.nv12", "stdout.json", "stderr.txt"))
        controls = ["-hide_banner", "-loglevel", "error", "-nostdin", "-n", "-threads", "1", "-filter_threads", "1"]
        subprocess.run([ff, *controls, "-i", media, "-an", "-sn", "-dn", "-frames:v", str(frames),
                        "-vf", "scale=in_range=tv:out_range=pc,format=yuv420p", "-threads:v", "1",
                        "-c:v", "rawvideo", "-f", "rawvideo", source], check=True)
        table = bytes(min(255, math.floor(255 * (k / 255) ** 0.8 + 0.5)) for k in range(256))
        require(hashlib.sha256(table).hexdigest() == LUT_HASH, "LUT digest mismatch.")
        lut.write_bytes(table)
        y, c = w*h, w*h//4
        width = y + 2*c
        prepared = digest(source)
        require(source.stat().st_size == frames*width, "Prepared I420 size mismatch.")
        require(a.smoke or prepared == source_hash, "Prepared I420 SHA-256 mismatch.")
        oracle = hashlib.sha256()
        with source.open("rb") as in_:
            for _ in range(frames):
                frame = in_.read(width)
                oracle.update(frame[:y].translate(table))
                uv = bytearray(2*c)
                uv[::2], uv[1::2] = frame[y:y+c], frame[y+c:]
                oracle.update(uv)
        expected = oracle.hexdigest()
        require(a.smoke or expected == output_hash, "Independent NV12 oracle SHA-256 mismatch.")

        inp = [ff, *controls, "-f", "rawvideo", "-color_range", "pc", "-color_primaries", colour,
               "-color_trc", colour, "-colorspace", colour, "-chroma_sample_location", "left",
               "-pixel_format", "yuv420p", "-video_size", f"{w}x{h}", "-i", source]
        expr = "lut=y='floor(255*pow(val/255,0.8)+0.5)':u=val:v=val"
        tail = ["-c:v", "rawvideo", "-threads:v", "1", "-color_range", "pc",
                "-pix_fmt", "nv12", "-f", "rawvideo", result]
        ff_lanes = ("ff-format", "ff-pixfmt")
        rlane = "rattle-o3-fused"
        argv = {
            "ff-format": [*inp, "-vf", expr + ",format=nv12", *tail],
            "ff-pixfmt": [*inp, "-vf", expr, *tail],
            rlane: [rattle, "--input", source, "--output", result, "--width", str(w), "--height",
                     str(h), "--luma-lut", lut, "--range-full", "--json"],
        }

        def measure(lane):
            with err.open("wb") as stderr, report.open("wb") as stdout:
                started = time.perf_counter()
                child = subprocess.Popen(argv[lane], stdin=subprocess.DEVNULL, stderr=stderr, stdout=stdout)
                _, status, usage = os.wait4(child.pid, 0)
                child.returncode = os.waitstatus_to_exitcode(status)
                seconds = time.perf_counter() - started
            require(child.returncode == 0, f"{lane} exited {child.returncode}: {err.read_text(errors='replace')[:300]}")
            if lane == rlane:
                reply = json.loads(report.read_bytes())
                require(reply["status"] == "ok" and reply["frames"] == frames, "Rattle report mismatch.")
            require(result.stat().st_size == frames*width and digest(result) == expected,
                    f"{lane}: output size or SHA-256 mismatch.")
            result.unlink()
            return (seconds, usage.ru_utime + usage.ru_stime, usage.ru_maxrss,
                    expected, usage.ru_utime, usage.ru_stime)

        if a.smoke:
            for lane in argv:
                measure(lane)
            print(f"{a.clip}: one-frame parity passed for both FFmpeg routes and Rattle; no timings recorded.")
            return

        startup = (["warm-up", k, *measure(k)] for k in argv)
        trial = {k: [] for k in ff_lanes}
        with (out / "runs.csv").open("x", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(("pair", "lane", "wall_s", "cpu_s", "rss_kib", "output_hash", "user_cpu_s", "system_cpu_s"))
            writer.writerows(startup)
            for i in range(4):
                for k in ff_lanes[::1 if i % 2 == 0 else -1]:
                    rec = measure(k)
                    trial[k].append(rec[0])
                    writer.writerow(("pilot", k, *rec))
            selected = min(ff_lanes, key=lambda k: st.median(trial[k]))
            lanes = selected, rlane
            runs = {k: [] for k in lanes}
            for i in range(pairs):
                for k in lanes[::1 if i % 2 == 0 else -1]:
                    rec = measure(k)
                    runs[k].append(rec)
                    writer.writerow((i+1, k, *rec))
                f.flush()

        stats = {}
        for k, records in runs.items():
            wall, cpus, rss, _, user, system = zip(*records)
            stats[k] = dict(wall_median_s=st.median(wall), p95_s=sorted(wall)[math.ceil(.95*pairs)-1],
                            variance_s2=st.variance(wall), median_cpu_s=st.median(cpus),
                            median_user_cpu_s=st.median(user), median_system_cpu_s=st.median(system),
                            max_rss_kib=max(rss), fps_by_wall_median=frames/st.median(wall))
        ratios = [x[0]/z[0] for x,z in zip(runs[selected], runs[rlane])]
        rng = random.Random(122038)
        boot = sorted(st.median(rng.choices(ratios,k=pairs)) for _ in range(20000))
        summary = dict(scope="Warm full-range raw I420 file read to NV12 output close, numeric luma gamma 0.8; no codec",
                       clip=a.clip, frames=frames, pairs=pairs, cpu=cpu, width=w, height=h,
                       ffmpeg_version=ffver, ffmpeg_sha256=digest(ff), ffmpeg_pinned_version=pinned,
                       rattle_version=rver, rattle_launcher_sha256=digest(rattle), rattle_core_sha256=digest(core),
                       input_media_sha256=media_hash, source_hash=prepared, output_hash=expected, lut_sha256=LUT_HASH,
                       ffmpeg_route=selected, route_trials=trial, stats=stats,
                       paired_ffmpeg_over_rattle=[st.median(ratios), boot[500], boot[19500]])
        (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Benchmark failed: {exc}") from exc
