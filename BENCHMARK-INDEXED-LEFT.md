# LEFT H.264 sparse previews: performance and parity

Measured Linux x86-64 AVX2 release: **v0.1.0-alpha.9**, package SHA-256
**3d637ea43428f94f3133cc881a57a356880a5753ff85803a08ddffe45349c184**.

![Original median end-to-end time for sequential FFmpeg CLI commands and Rattle; paired speed ratios and 95% intervals](assets/indexed-left-preview.svg)

Each job opens one local progressive 4K LEFT BT.709 limited H.264 MP4 and writes
the first display frame at or after each of seven requested times. It writes
packed 1080p and 540p I420 plus exact PTS JSON, then publishes the files together.
With two successive AREA reductions, both byte streams and the presentation
timestamps matched on every warm-up and timed observation. Both chroma stages
preserve LEFT; neither tool changes chroma siting during the timed job.

## Original sequential FFmpeg comparison

| 4K camera clip | Sequential FFmpeg median / p95 (s) | Rattle median / p95 (s) | Paired speed ratio (95% CI) |
| :-- | --: | --: | --: |
| Leopard at Mount Kenya (untouched) | 8.21 / 9.53 | 4.97 / 6.16 | 1.70× (1.61–1.76) |
| Jasper railway (retest) | 5.52 / 6.89 | 3.65 / 4.71 | 1.50× (1.31–1.65) |
| Athirapally Falls (retest) | 5.16 / 7.01 | 3.00 / 3.96 | 1.78× (1.66–1.82) |

| Clip | Faster of two sequential FFmpeg options | FFmpeg / Rattle CPU median (s) | FFmpeg / Rattle child peak RSS median (MiB) |
| :-- | :-- | --: | --: |
| Leopard at Mount Kenya (untouched) | 4 decode, 2 scale | 17.10 / 13.25 | 205.6 / 189.7 |
| Jasper railway (retest) | 4 decode, 2 scale | 11.86 / 9.38 | 200.7 / 184.9 |
| Athirapally Falls (retest) | 4 decode, 2 scale | 11.59 / 9.08 | 198.5 / 179.5 |

Peak RSS column is maximum child RSS as recorded by the harness, not the
sum of simultaneous processes. Pair ratio is the median of matched
FFmpeg-time/Rattle-time ratios, not the ratio of the two rounded medians.
Intervals are percentile bootstrap intervals over 12 paired blocks.

Linux VM, four fixed logical CPUs on AMD EPYC 7763; 12 balanced interleaved
blocks per clip after one warm-up per lane. Both CLI thread configurations
were fixed before the new Leopard footage was evaluated. Retests are
labelled because the railway was used to diagnose thread contention and
the waterfall was already measured with an earlier private build. The
earlier railway passed exactness but reached only 1.18× with the faster sequential
reference and had a slower p95. The posted package changes only LEFT
decoder scheduling from 3 to 4 threads relative to the mixed candidate.

## Same-CPU bounded parallel FFmpeg retest

![Paired speed ratios and intervals for the two bounded parallel FFmpeg controls](assets/indexed-left-parallel-audit.svg)

The same public alpha.9 binary was separately compared against multiple
independent FFmpeg CLI seek processes on the same four logical CPUs:
`parallel22` uses two commands with two decoder threads each;
`parallel41` uses four commands with one decoder thread each.
Each command uses one scale thread and one filter graph thread; outputs are
collected in request order and synced before atomic publication. Both pixel
streams and PTS matched in every warm-up and timed job. These are retests of
known clips, not fresh independent holdouts. The waterfall was not retested
with these parallel controls. There are 12 paired blocks per clip; intervals
use the same paired bootstrap convention as above.

| Clip | Bounded FFmpeg control | FFmpeg median / p95 (s) | Rattle median / p95 (s) | Paired ratio (95% CI) |
| :-- | :-- | --: | --: | --: |
| Jasper railway | parallel22 | 3.62 / 3.83 | 3.31 / 4.16 | 1.08× (0.95–1.15) |
| Jasper railway | parallel41 | 3.44 / 3.87 | 3.31 / 4.16 | 1.01× (0.92–1.07) |
| Leopard at Mount Kenya | parallel22 | 5.60 / 6.22 | 4.74 / 7.60 | 1.18× (0.93–1.20) |
| Leopard at Mount Kenya | parallel41 | 5.45 / 6.10 | 4.74 / 7.60 | 1.15× (0.84–1.21) |

Against the faster bounded parallel control on each clip, both 95% intervals
include equal speed, and Rattle has a slower p95 on both clips. The retest
does not establish a speed advantage over this parallel baseline.

Use [the full raw retest logs](evidence/indexed-left-parallel/) or
[the parallel control script](tools/sparse-preview/ffmpeg-dual-parallel.py)
for exact parameters. For the normalized fixtures and pinned FFmpeg build:

```sh
taskset -c 2-5 python3 tools/sparse-preview/ffmpeg-dual-parallel.py \
  --ffmpeg ./ffmpeg --input fixture.mp4 --output ff-parallel --lane parallel41
taskset -c 2-5 ./bin/rvl-preview --input fixture.mp4 --chroma left \
  --times 21/100,11/5,541/100,46/5,59/5,801/50,92/5 --output-dir rattle-run
cmp ff-parallel/out.1080 rattle-run/out.1080
cmp ff-parallel/out.540 rattle-run/out.540
```

## Exact comparator and reproduction

Pinned FFmpeg 9.1 CLI source: **74e4393595cf2b5857f0da925c4e0dd74ea306e5**.
The comparator uses native x86 assembly, AVX2 and pthreads, accurate
input seek per requested time, two SWS_AREA LEFT/LEFT filter stages,
one graph thread, and unrounded encode-input PTS. Settings: 4 decoder
threads / 2 swscale threads, or 3 / 1. Both references write both files
and sync before publishing. The original table uses the faster of two sequential lanes per clip. It does not rank bounded parallel execution.
Rattle uses its native O3 kernels for resizing and bundled FFmpeg
libraries for H.264 demux/decode. The comparison is of whole workflows,
not a claim that the Rattle kernel alone accounts for the difference.
No overall H.264, encoding, unsupported format, or non-Linux speed claim.

Requests: 21/100, 11/5, 541/100, 46/5, 59/5, 801/50 and 92/5 seconds. Camera
fixtures below use a 20-second, 480-frame, 4K progressive closed-GOP
H.264 encoding. The normalization was FFmpeg 7.1.6 with libx264 and
zscale where needed, and is outside the measured path. It is not the
timed FFmpeg 9.1 reference build. See the [source layout and commands](evidence/indexed-left-preview/README.md).

### Media attribution and normalized input fingerprints

- L. Shyamal, [Leopard Mount Kenya](https://commons.wikimedia.org/wiki/File:Leopard_Mount_Kenya.webm), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Original LEFT preserved; video-only first 20 seconds, normalized down to 24 fps and encoded as H.264. SHA-256 **cc69fd68c4dcef2118ba0999a22caf740f560a890bca61c3f2b0cbfbb4c1f77c**.
- VIARailMaddy, [VIA 645, Jasper](https://commons.wikimedia.org/wiki/File:VIA_645_Lumi_train_Venture_%2B_SCV-42,_Jasper,_Ontario,_April_22nd_2025_(Lumi).webm), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). VP9 container did not provide chroma siting; used the documented co-located default and explicitly resampled vertically to LEFT before the same normalization. SHA-256 **efe91c3ae40c9110e0b004bf0b0d5c8ff60bae6b177b3a6ce9bf099dab400e6a**.
- Shyamal, [Athirapally Falls](https://commons.wikimedia.org/wiki/File:Athirapally_falls.webm), [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Original LEFT preserved with the same H.264 normalization. SHA-256 **0918847d94bbe1739ca78b91b453d838f1a42d57a9b01e13f0df5a207c7979d7**.

No camera footage or derivatives are packaged. The bundled smoke clips are synthetic.
