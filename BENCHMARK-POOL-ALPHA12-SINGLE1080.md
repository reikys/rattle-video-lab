# alpha.12: 4K previews with one 1080p output

On a 60-second [NASA SDO observation](https://svs.gsfc.nasa.gov/14593/), alpha.12 read a normalized 4K H.264 file and wrote raw 1080p I420 preview frames for 32 fixed timestamps, plus presentation timestamps. It reached **1.94×** the speed of the conservative exact FFmpeg 9.1 control **FFmpeg grouped 4×1** (paired 95% interval **1.56–2.17×**). **Neither lane computed or wrote 540p.** This is a separate workload from the [dual-output alpha.12 test](BENCHMARK-POOL-ALPHA12.md), not an update of its ratios.

![Single 1080p output comparison against optimized FFmpeg 9.1](assets/alpha12-single1080.svg)

| Lane | Median wall time | p95 wall time |
|:--|--:|--:|
| Rattle alpha.12 | 15.87 s | 20.50 s |
| FFmpeg grouped 4×1 | 30.84 s | 37.51 s |
| FFmpeg stream 4/2 | 37.76 s | 46.55 s |

A maximum of four logical AMD EPYC 7763 CPUs was used for each lane. Four FFmpeg configurations were first screened in three rotations; the two fastest exact controls were fixed before 12 balanced paired blocks. Every screen, warm-up and measured output had identical pixels and timestamps, and each Rattle run confirmed CFR24. The ratio is the median of within-block ratios, not the quotient of independently summarized medians. No claim is made about other codecs, transcoding, platforms, or profiles.

[Raw timings](evidence/alpha12-single1080/runs.jsonl) · [Pinned binaries, exact input and 1080 output SHA](evidence/alpha12-single1080/identities.json) · [Screen](evidence/alpha12-single1080/screen.json) · [Summary](evidence/alpha12-single1080/summary.json) · [Replay](tools/sparse-preview/alpha12-single1080/REPRODUCE.md).
