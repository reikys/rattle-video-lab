# alpha.15 public archive versus grouped FFmpeg 9.1

The anonymously downloaded **Linux x86-64 AVX2 alpha.15** preview executable was **1.2274×** as fast as the faster tested grouped FFmpeg 9.1 configuration (paired median, **1.1988–1.2570×** bootstrap 95% interval). The median elapsed time went from **8.22 s to 6.62 s**. This is a local sparse-preview workload, not general video decoding, encoding or transcoding.

![Elapsed time, lower is better: 6.62 s for Rattle and 8.22 s for the faster grouped FFmpeg control.](assets/alpha15-public-vs-grouped.svg)

| Pipeline | Median elapsed time | p95 elapsed | Median CPU time | Paired FFmpeg/Rattle elapsed ratio |
|---|---:|---:|---:|---:|
| Published Rattle alpha.15 | 6.62 s | 7.07 s | 16.81 CPU-s | Reference |
| FFmpeg 9.1 grouped, 4 decoder / 2 filter threads per process | 8.22 s | 8.76 s | 28.97 CPU-s | 1.2274× [1.1988, 1.2570] |
| FFmpeg 9.1 grouped, 3 decoder / 1 filter threads per process | 8.36 s | 8.77 s | 28.16 CPU-s | 1.2684× [1.2152, 1.3033] |

Two concurrent clients use separate local 4K progressive H.264 CFR24 files, London Timelapse and Foster City Lagoon. For each client, the next job is revealed only when the previous durable output is confirmed. Both sides reuse the same five cached frames, compute the same misses, emit 17 frames at 12 distinct timestamps per client, and write complete 1080p I420 output plus exact source PTS. Four logical CPUs are shared by all children on one AMD EPYC 7763 cloud instance. Both FFmpeg lanes seek to the first miss in each revealed job and select all that job's missing frames in one decode, using LEFT area scaling. Process startup and output durability are timed; full reference decoding for byte/PTS checks is outside the benchmark time.

A separate warmup and four balanced screening blocks selected the two grouped controls. This report uses **12 new balanced three-lane blocks**, excluding screening and warmups, with **1,224 verified frame and PTS outputs**. The statistic is the median of the within-block ratios, not a ratio of the independently reported medians. All 36 timed lanes completed; no interpolated or restarted partial block is included. First-response p95 for Rattle vs grouped 4/2 was 0.56 vs 0.84 s on London and 2.17 vs 2.72 s on Foster.

A separate 12-block run used FFmpeg with one accurate seek and launch per missing timestamp. Against its faster tested lane the same package was **1.97×** (95% interval 1.92–2.01×, medians 6.61 and 13.00 s). Grouping improves the comparison, so the **1.23× grouped result** is the headline. Earlier candidate-build data used different frozen derivatives and should not be pooled with this dataset. These are the same underlying films in new normalizations, not new independent films or a claim about every input. No macOS, Windows, GPU, peak-memory, or generic codec claim.

- [Formal preregistration, build and input digests, and summary](evidence/alpha15-public-grouped.json)
- [Exact runs, excluding private machine identifiers](evidence/alpha15-public-grouped.jsonl)
- [Original asset attribution and workload recipe](SESSION-BENCH-RECIPE.md)
- [Released archive and SHA256SUMS](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.15)

For these normalizations, use the dimensions, frame rates, presets, and GOP parameters in the linked recipe. Explicitly set H.264 primaries, transfer and matrix to BT.709, limited range and LEFT chroma in both the coded stream and container. Validate exact normalized bytes against this run's input digests; the alternate digests in the original recipe are for another run. The separately prevalidated system FFmpeg encoder and pinned FFmpeg 9.1 comparison executable are different roles.
