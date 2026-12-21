# Alpha.17: two raw NV12 previews with fixed luma gamma

**1.44–1.46× the speed of tuned FFmpeg 9.1 on this file-to-file workload.**
The native Rattle O3 worker reads each packed 4K CENTER I420 frame once,
writes 1080p and cascaded 540p NV12, and applies the same fixed gamma-0.8 luma
curve **after** each resize. Both tools wrote the same bytes.

![Paired speed and measured times on Cloud, 2160p Demo, and the preregistered Rhine aerial holdout.](assets/alpha17-gamma-vs-ffmpeg.svg)

| Input | Rattle median / p95 | FFmpeg median / p95 | Paired speed [95% CI] | CPU time Rattle / FFmpeg |
| --- | ---: | ---: | ---: | ---: |
| Cloud timelapse | 85.04 / 127.31 ms | 132.19 / 163.83 ms | 1.45× [1.39, 1.64] | 73.18 / 207.16 ms |
| 2160p Demo | 80.46 / 152.80 ms | 119.83 / 216.37 ms | 1.46× [1.42, 1.60] | 70.36 / 196.27 ms |
| Rhine aerial (holdout) | 86.73 / 104.15 ms | 130.65 / 168.74 ms | 1.44× [1.41, 1.55] | 75.28 / 202.24 ms |

Each job read 12 raw frames and produced 12 at each resolution. Median input
throughput was **138–149 frames/s for Rattle** and **91–100 frames/s for FFmpeg**
on these jobs. Output was byte-identical in **5,760 timed output frames** across
all four lanes and three inputs. The candidate was slower in 1/20 Cloud pairs and 2/20 2160p Demo pairs;
none in the Rhine holdout, against the reported comparator. p95 is descriptive, based on 20 runs per lane.
The per-launch RSS field includes a pre-exec process high-water floor in the
Python launcher; it is retained in raw data but is not a native process
memory result. These are raw files, so compressed bitrate is not measured.

## Controls

- Linux x86-64 AVX2, four pinned logical CPUs on AMD EPYC 7763. Same hardware
  and cache policy for all lanes. Native Rattle compiler runs O3 unproved.
- FFmpeg 9.1 commit `74e4393595cf2b5857f0da925c4e0dd74ea306e5`,
  NASM 2.16.03, SIMD enabled, specialized minimal build with `lutyuv`.
  CLI SHA-256 `6f7ece3984b763c83c80dd3001f36c84624f2b611e886fbec3ee1c4e70244f40`.
- Screened graph/sws thread combinations 1/1, 2/2, 1/4 and 4/4. The finalists
  were 1/1, 1/4 and 4/4 (union of the two fastest screening medians per
  developing input). Twenty balanced four-lane blocks per clip, one warm-up
  per lane excluded. For each clip report the **least favorable paired median**
  of the three FFmpeg controls. Percentile paired bootstrap, 30,000 resamples.
- Both time the file read, filter/scale and NV12 conversion, writes, output
  fsync, no-replace directory promotion and parent fsync. Independent SHA
  checks are outside the timer. The oracle builds an ordinary FFmpeg area
  cascade plus a separate Python numeric LUT applied to each luma plane.
- This is not the default no-gamma CLI, an H.264 decode test, an in-memory
  kernel-only speedup, a cold-cache comparison, or a general transcode claim.
  No GPU, Mac or Windows benchmark was performed.

## Reproduce

[Runtime and output hashes](docs/evidence/alpha17/freeze.json) ·
[Trial order](docs/evidence/alpha17/schedule.json) ·
[Raw runs](docs/evidence/alpha17/runs.jsonl) ·
[Summary](docs/evidence/alpha17/summary.json) ·
[Prescreen](docs/evidence/alpha17/prescreen.json) ·
[Runner](tools/replay-gamma-alpha17.py) ·
[Build reference FFmpeg](tools/build-reference-gamma-alpha17.sh).

| Source (original 4K WebM) | Creator and licence | Raw input identifier |
| --- | --- | --- |
| [Cloud timelapse](https://commons.wikimedia.org/wiki/File:Cloud_timelapse.webm) | John Fowler · [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | cloud |
| [2160p Demo](https://commons.wikimedia.org/wiki/File:2160p_Demo_-_3840x2160_pixel_4k_Video_-_a_timelapse_project_by_Florian_Friedrich.webm) | Florian Friedrich (WWWPlayerDE) · [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) | florian |
| [Rhine-aerial 140426](https://commons.wikimedia.org/wiki/File:Rhine-aerial_140426.webm) | Quahadi · [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | rhine-aerial |

Use source WebM files, not Commons preview transcodes. Original SHA-256:
Cloud `a9d1201aec3cef2cc2d25b6fa861c63cb6fbc29b87f19fa6d264c3eaa73136e4`,
2160p Demo `19ef30964cd9c19ae26730e78787d9b591153547be8421e8e3dd489cef915654`,
Rhine aerial `866981ffd3b76e4f6e79295a61313becea881e0e6d570b7c80e7021b6542a2e0`.
Run the following with Debian FFmpeg 7.1.6 **only to prepare fixtures**.
Twelve frames after 5s were extracted without storage of chroma metadata.
The benchmark assigns CENTER to the numeric raw samples for its geometry;
it does not assert the original WebM files are tagged CENTER. The clips
are not redistributed in the package.

```sh
mkdir -p fixtures
for clip in cloud florian rhine-aerial; do
  ffmpeg -nostdin -hide_banner -loglevel error -ss 5 -threads:v 2 \
    -i "$clip.webm" -an -map 0:v:0 -frames:v 12 -pix_fmt yuv420p \
    -threads:v 1 -f rawvideo "fixtures/$clip.center.i420"
done

# Set library paths for your reference build as appropriate.
taskset -c 2-5 python3 tools/replay-gamma-alpha17.py \
  /absolute/path/to/ffmpeg /absolute/path/to/bin/rattle-pyramid-nv12 \
  fixtures /absolute/path/to/trusted/work-directory
```

Choose four logical CPUs available on your host. Different FFmpeg build
hashes are identified explicitly in the runner, so a matching result on
another build is a new replication, not the published measurement.
The package also includes an independently generated synthetic sample and
checksums for both default and gamma modes. See the [quick start](RAW-DUAL-NV12-GAMMA.md).
