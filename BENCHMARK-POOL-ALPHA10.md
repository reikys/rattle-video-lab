# Alpha.10 indexed dual previews: matched parallel comparison

For `--outputs 1080`, see the [separate single-output benchmark](BENCHMARK-POOL-ALPHA10-SINGLE.md).

Seven requested presentation times from one progressive 4K LEFT H.264 MP4. Rattle produces both raw 1080p and 540p I420 plus an exact PTS manifest. All outputs matched the independent oracle. Both programs publish and sync their complete result, and both ran under Linux on four fixed logical CPUs of the same AMD EPYC 7763 machine.

![Paired speed ratios with 95% intervals against bounded parallel FFmpeg](assets/pool-alpha10-parallel.svg)

| Clip | Tested reference | FFmpeg median / p95 (s) | Rattle median / p95 (s) | Paired speed ratio (95% CI) | FFmpeg / Rattle CPU median (s) | Max child RSS median (MiB) |
| :-- | :-- | --: | --: | --: | --: | --: |
| Ohio Falls Bridge | parallel41 | 4.14 / 5.16 | 2.83 / 3.45 | 1.41× (1.37–1.51) | 11.50 / 9.68 | 117.6 / 93.3 |
| Jasper railway | parallel41 | 3.61 / 4.29 | 2.99 / 3.82 | 1.24× (1.15–1.32) | 10.34 / 9.38 | 117.3 / 93.1 |
| Leopard | parallel41 | 5.37 / 6.11 | 4.25 / 4.69 | 1.34× (1.24–1.37) | 15.68 / 14.84 | 121.2 / 96.0 |

Ohio Falls Bridge was preselected before download and not used to tune the package. It uses the final archive. Train and Leopard are known retests on the same executable and library bytes. The earlier Ohio measurement used that same executable/library triplet, before a documentation-only archive refresh: 1.33×.

The FFmpeg reference is pinned 9.1 (74e4393595cf2b5857f0da925c4e0dd74ea306e5), compiled with NASM/native AVX2 and pthreads. For each clip the headline uses the matching control with the lower paired speed ratio, rather than choosing by marginal median time alone. On Ohio, parallel41 is the more conservative paired comparison and also has the lower p95; parallel22 has a slightly lower standalone median. `parallel22` is two simultaneous jobs, two decode threads each. `parallel41` is four one-thread jobs. Both produce the same sequential AREA reductions with correct LEFT siting and same output timebase. Each command uses one filter graph/scale thread, and the compute budget stays four CPUs.

Wall time starts with program launch and ends when the synced new output is published and the command exits. Each test uses 12 balanced paired blocks plus one warm-up per lane. Intervals are percentile bootstrap intervals of within-block speed ratios. RSS is a maximum child measurement, not peak simultaneous aggregate; times and paired ratios need not divide exactly. Full data includes both references.

The candidate uses genuine Rattle O3 specialized (unproved) kernels, while H.264 demux/decode uses the bundled FFmpeg libraries. The gain is for this exact task, not a Rattle-only core, all H.264 processing, transcoding, or every FFmpeg invocation.

Holdout source: Antony-22, [Ohio Falls Bridge 2025g](https://commons.wikimedia.org/wiki/File:Ohio_Falls_Bridge_2025g.webm), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Progressive first 20 seconds normalized using the documented same LEFT, H.264, CFR24 480-frame recipe. The original 4K source reported explicit LEFT and BT.709 limited range; colors were not inferred or relabeled. We distribute no source or derived footage. Known train and leopard clip attribution/recipe are in [the earlier benchmark](BENCHMARK-INDEXED-LEFT.md).

Reproduce with [the normalization script](tools/sparse-preview/normalize-left-fixture.sh), [parallel FFmpeg comparator](tools/sparse-preview/ffmpeg-dual-parallel.py), and [raw observations](evidence/pool-alpha10/):

```sh
taskset -c 2-5 python3 tools/sparse-preview/ffmpeg-dual-parallel.py --ffmpeg ./ffmpeg --input fixture.mp4 --output ff --lane parallel41
taskset -c 2-5 ./bin/rvl-preview --input fixture.mp4 --times 21/100,11/5,541/100,46/5,59/5,801/50,92/5 --chroma left --parallel 4 --output-dir rattle-run
cmp ff/out.1080 rattle-run/out.1080 && cmp ff/out.540 rattle-run/out.540
python3 -c 'import json; assert json.load(open("ff/pts.json")) == json.load(open("rattle-run/pts.json"))'
```
