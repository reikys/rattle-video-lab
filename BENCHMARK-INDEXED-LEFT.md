# LEFT H.264 sparse previews: performance and parity

Measured Linux x86-64 AVX2 release: **v0.1.0-alpha.9**, package SHA-256
**3d637ea43428f94f3133cc881a57a356880a5753ff85803a08ddffe45349c184**.

![Median end-to-end time for the pinned optimized FFmpeg CLI and Rattle; paired speed ratios and 95% intervals](assets/indexed-left-preview.svg)

Each job opens one local progressive 4K LEFT BT.709 limited H.264 MP4 and writes
the first display frame at or after each of seven requested times. It writes
packed 1080p and 540p I420 plus exact PTS JSON, then publishes the files together.
With two successive AREA reductions, both byte streams and the presentation
timestamps matched on every warm-up and timed observation. Both chroma stages
preserve LEFT; neither tool changes chroma siting during the timed job.

## Read-to-write time

| 4K camera clip | Optimized FFmpeg median / p95 (s) | Rattle median / p95 (s) | Paired speed ratio (95% CI) |
| :-- | --: | --: | --: |
| Leopard at Mount Kenya (untouched) | 8.21 / 9.53 | 4.97 / 6.16 | 1.70× (1.61–1.76) |
| Jasper railway (retest) | 5.52 / 6.89 | 3.65 / 4.71 | 1.50× (1.31–1.65) |
| Athirapally Falls (retest) | 5.16 / 7.01 | 3.00 / 3.96 | 1.78× (1.66–1.82) |

| Clip | Fastest FFmpeg option | FFmpeg / Rattle CPU median (s) | FFmpeg / Rattle child peak RSS median (MiB) |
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
earlier railway passed exactness but reached only 1.18× with the fastest
reference and had a slower p95. The posted package changes only LEFT
decoder scheduling from 3 to 4 threads relative to the mixed candidate.

## Exact comparator and reproduction

Pinned FFmpeg 9.1 CLI source: **74e4393595cf2b5857f0da925c4e0dd74ea306e5**.
The comparator uses native x86 assembly, AVX2 and pthreads, accurate
input seek per requested time, two SWS_AREA LEFT/LEFT filter stages,
one graph thread, and unrounded encode-input PTS. Settings: 4 decoder
threads / 2 swscale threads, or 3 / 1. Both references write both files
and sync before publishing. The table uses the faster tested lane per clip.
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
