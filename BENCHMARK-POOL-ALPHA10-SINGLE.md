# Alpha.10 single 1080p indexed previews

Separate from the [dual-output speed study](BENCHMARK-POOL-ALPHA10.md). This uses the same released alpha.10 binary on seven requested times from progressive 4K LEFT H.264 MP4, but requests `--parallel 4 --outputs 1080`. No 540p output is computed or written in either lane. All 39 observations per clip matched the independent 1080p pixel and PTS oracle.

![Paired speed ratios for 1080p-only matching work](assets/pool-alpha10-single.svg)

| Clip | Bounded reference | FFmpeg median / p95 (s) | Rattle median / p95 (s) | Paired speed ratio (95% CI) |
| :-- | :-- | --: | --: | --: |
| Staircase Falls | parallel41 | 4.32 / 4.70 | 3.35 / 3.57 | 1.29× (1.23–1.34) |
| Ohio Falls Bridge | parallel41 | 3.83 / 4.46 | 2.86 / 3.55 | 1.35× (1.28–1.44) |

The equal-budget Linux retest uses the same four logical AMD EPYC 7763 CPUs, pinned FFmpeg 9.1 native assembly and the two bounded parallel single-output controls `parallel22` and `parallel41`. The table uses the more conservative paired speed ratio, not the most favorable setting; 12 balanced blocks with exact PTS and percentile bootstrap intervals. The interval compares the within-block ratios, not rounded absolute times.

Staircase Falls was frozen before download and not used to tune alpha.10. Source: G. Edward Johnson, [Staircase Falls timelapse](https://commons.wikimedia.org/wiki/File:Staircase_Falls_timelapse_Yosemite_CA_2023-07-13_07-23-07_1.webm), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Actual VP9 metadata was explicit LEFT, BT.709 limited; the first 20 seconds were normalized to the same 24 fps closed-IDR progressive 4K H.264 protocol. Original and derived media are not distributed. Ohio was already used in the dual benchmark and is a known retest.

Replay with the [same normalization](tools/sparse-preview/normalize-left-fixture.sh), [one-output FFmpeg control](tools/sparse-preview/ffmpeg-single-output-parallel.py), and [paired observations and hash provenance](evidence/pool-alpha10-single/).

```sh
taskset -c 2-5 python3 tools/sparse-preview/ffmpeg-single-output-parallel.py --ffmpeg ./ffmpeg --input fixture.mp4 --output ff-1080 --lane parallel41
taskset -c 2-5 ./bin/rvl-preview --input fixture.mp4 --times 21/100,11/5,541/100,46/5,59/5,801/50,92/5 --chroma left --parallel 4 --outputs 1080 --output-dir rattle-1080
cmp ff-1080/out.1080 rattle-1080/out.1080
python3 -c 'import json; assert json.load(open("ff-1080/pts.json")) == json.load(open("rattle-1080/pts.json"))'
```

This validates a different fixed workload using the existing alpha.10 package. It does not establish speed for arbitrary compressed-video processing, reencoding, other formats, or other operating systems.
