# 4K raw I420 to 1080p and 540p NV12: alpha.16 vs FFmpeg 9.1

**1.28–1.32× paired median speed on the 2160p Demo fixture**, measured in
two runs against the stronger of the two finalist FFmpeg settings. The Cloud
speed advantage was inconclusive on replay. This is file-to-file scaling and
packing, not a kernel-only measurement and not a compressed-video benchmark.

![Paired ratios with 95% intervals and actual latencies. The Cloud p95 is slower with Rattle.](assets/alpha16-raw-nv12-vs-ffmpeg.svg)

| Input | Rattle median / p95 | FFmpeg median / p95 | Paired speed (95% CI) | CPU-s Rattle / FFmpeg | Peak RSS KiB Rattle / FFmpeg |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cloud timelapse | 65.38 / 152.32 ms | 80.95 / 149.66 ms | 1.33× [1.06, 1.87] | 0.0548 / 0.1502 | 14,848 / 96,046 |
| 2160p Demo | 61.53 / 79.80 ms | 80.36 / 133.27 ms | 1.32× [1.24, 1.51] | 0.0501 / 0.1498 | 17,152 / 89,020 |

Each job processed 12 input frames and produced 12 frames at each resolution.
Median input throughput was 184 vs 148 fps (Cloud) and 195 vs 149 fps
(2160p Demo). The **Cloud p95 was 2.66 ms slower**. Tail values use 12 blocks and
are descriptive. CPU sums user and system time of the child process tree;
RSS is a per-process high-water mark, not combined resident memory. Outputs
were byte-identical to the FFmpeg oracle for all **1,728 timed output frames**
across two clips and all three lanes. There is no measured compression quality
or bitrate because these are packed raw bytes.

## Same-host replay

| Input | Rattle median / p95 | FFmpeg median / p95 | Paired speed (95% CI) | CPU-s Rattle / FFmpeg | Peak RSS KiB Rattle / FFmpeg |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cloud timelapse | 74.81 / 129.77 ms | 83.20 / 113.68 ms | 1.10× [0.79, 1.34] | 0.0585 / 0.1483 | 15,232 / 85,422 |
| 2160p Demo | 62.56 / 102.85 ms | 83.37 / 137.72 ms | 1.28× [1.23, 1.42] | 0.0518 / 0.1654 | 17,532 / 93,400 |

A fresh replay on the same host used the same binaries, fixtures and trial
layout. The 4/4 graph/scale finalist was the stronger paired control on the
2160p Demo replay; the first run used 1/4. All 1,728 timed outputs again matched
byte for byte. Cloud did not confirm a speed advantage and its p95 was slower
on both runs. This is repeatability on one host, not cross-host validation.

## Controls and scope

Native Rattle O3, compiler and source pinned in the
[build script](tools/build-raw-dual-nv12-alpha16.sh), vs FFmpeg 9.1
`74e4393595cf2b5857f0da925c4e0dd74ea306e5`, x86 SIMD enabled on the same
four logical CPUs of an AMD EPYC 7763 Linux host. The tested FFmpeg CLI SHA-256
was `128de48ec204ea199e411bb6dd8509bc5038d02b8a2ad76f8a5761daa468657a`.
The tested Rattle launcher and native worker hashes are in the freeze record.
Both jobs read a packed 3840×2160 8-bit I420 file and create two separate raw
NV12 files through the same pixel geometry: 2×2 area to 1920×1080, then another
separately rounded 2×2 stage to 960×540. Output file and directory fsync plus
same-filesystem no-replace publication are included. Hash checks are outside
the timed region. No cold-cache, GPU, H.264, other chroma siting or general
transcoding claim.

Screened FFmpeg filter/scale threading 1/1, 2/2, 4/4 and 1/4. Used 1 graph
thread/4 swscale threads and 4/4 in the formal comparison; report the one with
the smaller paired median speedup in each input and run. Each clip has one
excluded warm-up per lane and 12 balanced three-lane blocks. Ratios are the
median of paired wall-time ratios with percentile intervals from 30,000 paired
bootstrap resamples, not ratios of the separate wall-time medians. Native
worker fuses U/V packing into the downscale loops rather than writing a
full-size planar intermediate and traversing it again to pack.

## Data and replay

[Fixture and binary hashes](docs/evidence/alpha16/freeze.json) ·
[Expected output hashes](docs/evidence/alpha16/oracle.json) ·
[Prescreen](docs/evidence/alpha16/screen.json) ·
[Per-run wall time, CPU and RSS](docs/evidence/alpha16/runs.jsonl) ·
[Summary and paired ratios](docs/evidence/alpha16/summary.json) ·
[Replay runs](docs/evidence/alpha16/replay-runs.jsonl) ·
[Replay summary](docs/evidence/alpha16/replay-summary.json).

- [Cloud timelapse](https://commons.wikimedia.org/wiki/File:Cloud_timelapse.webm),
  John Fowler, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/).
- [2160p Demo](https://commons.wikimedia.org/wiki/File:2160p_Demo_-_3840x2160_pixel_4k_Video_-_a_timelapse_project_by_Florian_Friedrich.webm),
  Florian Friedrich (WWWPlayerDE), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).

The performance inputs derive from normalized CFR24 MP4 copies of these
videos (scale geometry 3840×2160; progressive 8-bit 4:2:0). The raw benchmark
interprets the numeric samples as CENTER; this is not a claim that the source
chroma siting is CENTER or that the raw extraction preserved siting metadata.
Clip media are not redistributed. For exact archived comparisons, start with
normalized intermediates `cloud.mp4` and `florian.mp4` with respective SHA-256
`b65426facde738d4132aff0c0576d776f76e17bfab0a28c0319cd314f81ae0b4` and
`37d22d1b9cad7b31cde48c83496c19427b73a4f51c979dcad7d3f8edc5962b08`;
an alternative normalization is a new comparison. The reported raw hashes
were independently regenerated from these intermediates using:

```sh
mkdir fixtures
for clip in cloud florian; do
  ffmpeg -nostdin -hide_banner -loglevel error -ss 5 -i "$clip.mp4" \
    -map 0:v:0 -an -frames:v 12 -pix_fmt yuv420p -threads:v 1 -f rawvideo \
    "fixtures/$clip.center.i420"
done
taskset -c 2-5 python3 tools/replay-raw-dual-nv12.py \
  /path/to/ffmpeg /path/to/bin/rattle-pyramid-nv12 fixtures /path/to/work
```

Choose four logical CPUs available to the current process, and use a trusted
local filesystem. The replay requires the exact packaged binary and fixture
hashes. The CLI [quick start](RAW-DUAL-NV12.md) instead uses a generated one-frame
fixture included in the download, so end-to-end correctness can be checked
without obtaining these clips. Source archive reproduction was byte-for-byte
with GCC 14.2.0 and the pinned native compiler on the test Linux system.
