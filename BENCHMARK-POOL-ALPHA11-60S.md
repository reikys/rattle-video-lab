# alpha.11: 60-second 4K input, two preview workloads

Separate exact-sample timing on the already published [alpha.11 Linux archive](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.11), four AMD EPYC 7763 logical CPUs. Both 1080p and 540p raw I420 bytes plus presentation timestamps matched a separate oracle in every measured run. Each workload used 12 balanced paired blocks after the warmups.

| Requested frames | Conservative FFmpeg 9.1 | Rattle / FFmpeg wall medians (s) | Rattle / FFmpeg p95 (s) | Paired speedup (95% CI) |
| :-- | :-- | --: | --: | --: |
| 32 timestamps across 60 s | grouped 4×1 | 11.82 / 16.36 | 13.06 / 17.87 | 1.40× (1.34–1.46) |
| Seven late timestamps | grouped 2×2 | 3.05 / 3.93 | 3.55 / 5.60 | 1.24× (1.17–1.32) |

![60-second-source benchmark with two separately frozen timestamp workloads](assets/pool-alpha11-60s.svg)

The independent source is [NASA SVS / SDO, May 2024 solar observations](https://svs.gsfc.nasa.gov/14593/), seconds 8–68. This is different footage from the [earlier 20-second SDO CENTER study](BENCHMARK-POOL-ALPHA11-CENTER.md) and the [ISS LEFT study](BENCHMARK-POOL-ALPHA11.md). LEFT-to-CENTER resampling was explicit, producing progressive limited BT.709 4K 24 fps H.264 with closed IDRs. This setup work was outside the timers. The source media and derived clips are not bundled; no NASA endorsement.

The 32 requests were 1/4 + (37/20)j seconds for j=0…31. The second workload used the last seven requests on the same source; its streaming FFmpeg controls started with the first-request accurate seek, not a decode from time zero. For each workload, two streaming and two grouped FFmpeg 9.1 paths were screened on exact output, and the two fastest valid controls went into the paired comparison. The table uses the conservative control with the lower paired speedup; for the late-seven task the other finalist (stream42) had a slightly lower standalone median of 3.89 s, but a larger paired speedup estimate of 1.28×. Both methods read local files and sync and atomically publish both raw outputs and PTS. Pairs are not pooled across workloads. This is not a claim about transcoding, encoding, audio, other platforms, or untested video.

[32-timestamp pairs](evidence/alpha11-60s/32-pairs.csv) · [Late-seven pairs](evidence/alpha11-60s/7-pairs.csv) · [Replay sources and exact metadata](tools/sparse-preview/alpha11-60s/REPRODUCE.md)
