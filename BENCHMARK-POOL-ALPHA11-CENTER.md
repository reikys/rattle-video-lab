# alpha.11: 32 timestamps with CENTER chroma

**1.37× against the conservative optimized FFmpeg 9.1 control** on a second, separate real-video workload. Both raw output sizes (1080p and 540p) and presentation timestamps matched bit for bit. This uses the unchanged [released alpha.11 Linux archive](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.11).

![Alpha.11 CENTER benchmark: 4.61 s vs 6.24 s against FFmpeg 9.1, paired 1.37×, 95% interval 1.27–1.48.](assets/pool-alpha11-center.svg)

The predeclared segment is seconds 8–28 of [NASA SDO's A Week Filled with Flares, August 2022](https://svs.gsfc.nasa.gov/14202/), an edited presentation of actual solar observations. We explicitly resampled LEFT to CENTER, not just changed the tag; the resulting 8-bit limited BT.709 4K 24 fps H.264 clip was independently probed. Source and normalization were outside the timer. Neither source nor derived media is distributed. NASA is the source, not an endorser.

The same four AMD EPYC 7763 logical CPUs processed 32 fixed requests at `j × 3/5` seconds (`j=0…31`) through local file input, decoding, resizing, output sync and atomic terminal publication. The first displayed frame at or after each requested time was selected. All timed outputs matched an independent pixel and PTS oracle. Both stream-once and grouped pinned FFmpeg 9.1 options were screened with the oracle; the two strongest valid controls were frozen before the candidate timings. At final comparison, group41 was the conservative paired control.

| Pipeline | Median wall (s) ↓ | p95 wall (s) ↓ | Median CPU (s) ↓ |
| --- | ---: | ---: | ---: |
| Rattle Video Lab alpha.11 | 4.61 | 5.25 | 15.82 |
| FFmpeg 9.1 grouped 4×1 | 6.24 | 7.83 | 19.79 |
| FFmpeg 9.1 grouped 2×2 | 6.70 | 8.67 | 20.07 |

Paired 95% bootstrap interval against group41: **1.27–1.48×**, over 12 balanced randomized blocks. Ratios are computed within blocks. This is separate from the [ISS LEFT workload](BENCHMARK-POOL-ALPHA11.md), not pooled with it. No general H.264/transcode, audio, other platforms or encoding advantage is implied.

[Paired observations](evidence/alpha11-center/paired-runs.csv) · [Source and exact hashes](evidence/alpha11-center/summary.json) · [Reproduction](tools/sparse-preview/alpha11-center/REPRODUCE.md)
