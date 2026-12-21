# Concurrent preview sessions: native Rattle vs optimized FFmpeg 9.1

**1.37×** paired speedup (95% interval **1.23–1.45×**) for two independent 4K H.264 preview sessions sharing four logical AMD EPYC 7763 CPUs. FFmpeg got the same bounded frame reuse. All selected pixels and original source timestamps matched. This specific preview operation is not a general transcoding benchmark.

![Two concurrent 4K preview sessions: Rattle alpha.14 is 1.37× versus optimized FFmpeg 9.1, with a 1.23–1.45× paired 95% interval.](assets/alpha14-session-vs-ffmpeg.svg)

| Lane | Total median (s) | Total p95 (s) | Aggregate CPU median (s) | Paired speedup of alpha.14 |
|:--|--:|--:|--:|--:|
| Rattle alpha.14 native session | **11.13** | **13.39** | **27.19** | Reference |
| FFmpeg 9.1, stream42, same reuse | 15.18 | 16.47 | 53.20 | **1.37× [1.23, 1.45]** |
| FFmpeg 9.1, stream31, same reuse | 15.41 | 17.20 | 52.27 | 1.38× [1.21, 1.53] |
| Published Rattle alpha.13, no session reuse | 14.48 | 15.18 | 44.50 | 1.27× [1.15, 1.34] |

FFmpeg stream42 was the conservative matched comparator. The exact paired median is 1.366951 (not the quotient of independently computed lane medians). Median paired CPU savings versus stream42 were 48.9%. First-response p95 versus that lane: London **1.35 vs 2.14 s**, Foster **3.89 vs 4.63 s** on this sample. No peak RSS or isolated kernel-time claim.

## Controlled workload

- Two clients, one immutable local video per client. They start together and reveal each of four jobs only after receiving the prior reply. Jobs request index sets [0,1,2,3], [2,3,4,5], [4,5,6,7], [7,8,9,10,11] over each clip's 12 preset source timestamps: 17 requested and 12 unique frames per client with cold application cache, warmed OS pages.
- Each result is a separate 1920×1080 8-bit I420 file with original exact PTS (time base 1/12288). Both Rattle session and FFmpeg cache only previously confirmed exact output, compute the same misses, and durably publish without overwrite. Session startup and result publication are included. Independent decoder/oracle checks run after both clients complete, outside timing. CPU includes the launcher and its reaped children across the measured session; native per-job CPU is unmeasured.
- Two real clips: London Timelapse and a preselected, newly admitted Foster City Lagoon derivative, both 4K H.264 Main 24 fps LEFT, limited BT.709 after normalization. Four logical CPUs fixed, no GPU/VideoToolbox. Different inputs/settings and the earlier overlapping batch benchmark are separate measurements.
- FFmpeg 9.1 (revision 74e4393595cf2b5857f0da925c4e0dd74ea306e5) uses optimized SIMD. Same-cache reference lanes were screened independently under the same overall CPU affinity; stream42 and stream31 were the two fastest screened configurations here. They use 4/2 and 3/1 decoder/filter thread controls respectively, accurate seeks, exact PTS selection, LEFT area scaling, and identical pixel and PTS validation. Partitioned and grouped screened lanes are not substituted for the faster reference.
- Four warmups plus 12 fully balanced four-lane blocks (52 concurrent runs, 416 individual checked outputs). The interval is a percentile bootstrap of 12 within-block ratios (20,000 resamples). The named test binary is rvl-preview 0.1.0-alpha.14, SHA256 568985bf169267fd2d04407357dd36ad9bbfddcadc263a535297917ec22a7946. The companion Rattle O3 kernel/scanner and FFmpeg libraries are unchanged from alpha.13.

## Verify and reproduce

Run the [session quick start](SESSION-PREVIEW.md) with the included synthetic CENTER/LEFT samples; they are correctness fixtures, not benchmark media. See [machine-readable measurements](evidence/preview-session-alpha14.json), [individual runs and PTS checks](evidence/preview-session-alpha14.jsonl), and [datasets and reproduction recipe](SESSION-BENCH-RECIPE.md). Hosts and workloads outside this scope are not verified, including macOS and Windows.
