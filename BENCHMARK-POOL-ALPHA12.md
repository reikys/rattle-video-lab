# 4K H.264 previews: sealed alpha.12 vs. optimized FFmpeg 9.1

Both methods read local 4K H.264 and write the same 32 requested frames as 1080p and 540p raw I420, plus presentation timestamps. Both complete file synchronization and no-clobber publication. This measures the preview workflow, not the resize kernel alone.

| 60-second input | Rattle / FFmpeg wall medians | Rattle / FFmpeg p95 | Paired speedup (95% interval) |
|:--|--:|--:|--:|
| ISS Earth observation | 9.36 / 15.93 s | 11.95 / 22.76 s | **1.85× (1.66–1.96)** |
| Independent SDO observation | 14.24 / 24.50 s | 15.89 / 30.77 s | **1.76× (1.67–1.89)** |

![Measured 4K H.264 preview time for both 60-second sources](assets/cfr24-vs-ffmpeg.svg)

Four AMD EPYC 7763 logical CPUs on Linux x86-64 AVX2. Each clip used 12 balanced blocks across the three lanes after warm-ups. All three lanes matched both raw hashes and the independent PTS list in every run. Every candidate invocation reported `decode_route=cfr24`. The comparator was the fastest eligible grouped 4×1 FFmpeg 9.1 path in each fixture's preceding screening (four single-thread slots with the same CPU budget). These are separate clip-specific estimates and not pooled. Paired speedup is the median of within-block FFmpeg/Rattle elapsed-time ratios; it is not the quotient of separate wall medians. The percentile bootstrap resamples those 12 ratios.

Alpha.11 is included as a secondary reference, not the product headline. On ISS, alpha.12 had a better paired result and p95, but its separate median was slightly slower (9.36 s vs 9.33 s). On SDO, separate medians were 14.24 s and 15.78 s. An opt-in attempt can also fall back to standard decoding. No speed claim is made for that path, unverified inputs, single-output mode, or transcoding and encoding.

**Raw comparisons and exact artifact identities:** [CSV summary](evidence/alpha12/summary.csv) · [ISS runs](evidence/alpha12/iss-runs.jsonl) · [SDO runs](evidence/alpha12/sdo-runs.jsonl) · [ISS identities](evidence/alpha12/iss-identities.json) · [SDO identities](evidence/alpha12/sdo-identities.json) · [Replay and normalization](tools/sparse-preview/alpha12/REPRODUCE.md).
