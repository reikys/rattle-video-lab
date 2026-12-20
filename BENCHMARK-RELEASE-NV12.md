# Release-to-release raw NV12 benchmark

**Alpha.5 was 31.39× as fast as alpha.1** (95% paired bootstrap interval
22.71–38.64), and **3.42× as fast as FFmpeg 9.1** (2.36–6.21), on this
one matched test. The major jump was alpha.2 → alpha.3: **32.32×**
(27.00–34.95). The later releases are not measurably faster than alpha.3
on this exact test. Their feature improvements are independent.

![Measured raw conversion across the five releases and FFmpeg](assets/release-nv12-comparison.svg)

| Release | Median wall time | p95 | Paired speed vs alpha.1 (95% interval) |
|:--|--:|--:|--:|
| alpha.1 | 295.8 ms | 412.1 ms | 1.00× (baseline) |
| alpha.2 | 300.4 ms | 444.9 ms | 0.99× (0.90–1.07) |
| alpha.3 | 9.7 ms | 14.4 ms | 31.74× (26.22–34.75) |
| alpha.4 | 9.0 ms | 28.6 ms | 32.45× (24.09–38.68) |
| alpha.5 | 9.3 ms | 94.0 ms | 31.39× (22.71–38.64) |
| FFmpeg 9.1 | 38.8 ms | 71.4 ms | 10.02× (4.94–12.56) |

Alpha.5's p95 was higher in this small sample. The aggregate values above
are not throughput, H.264 decode or encode measurements, general FFmpeg
replacements, or evidence of 4K resize speed. Stage0-vs-O3 CLI startup and
file finalization are included, so this is not a compiler microbenchmark.

## Protocol

- Linux x86-64, one logical CPU for each process; warm caches, fresh output
  file, no LUT or resize in the timed commands. The input was a fixed,
  real-motion-derived raw fixture prepared to 960×540 I420 in advance,
  24 frames. Input SHA-256:
  `f3585fa0caf2a0183cb45666bdb822dad901070d32c7f536643d8b0ca486b47b`.
  NV12 output SHA-256:
  `a97d78e5d3f58ecec03c9257172e252135f205b7c1f46843a2bd4655b8478dbb`.
  The source footage and prepared input are not redistributed here.
- All five downloads were verified against their release SHA256SUMS.
  The exact FFmpeg 9.1 revision was
  `74e4393595cf2b5857f0da925c4e0dd74ea306e5`, assembly enabled.
- One warm-up per lane, then 12 blocks with one run of each of the six
  lanes in a fixed, shuffled order. Wall time includes process launch, file
  I/O and closing the file, not SHA checks, preparation, or disk fsync.
  Every output matched the reference byte-for-byte. Ratios are computed
  within blocks; do not divide two standalone medians. Bootstrap intervals
  resample blocks and are descriptive, especially at this sample size.
- [Exact raw runs](evidence/release-nv12/runs.jsonl) ·
  [Machine-readable summary](evidence/release-nv12/summary.json)

## Replay with your own input

Run the following on Linux x86-64-v3 with a mounted /proc and a trusted
output filesystem. Point it at a local regular file with exactly 24
packed 960×540 I420 frames, the pinned FFmpeg executable and the
unmodified `bin/rattle-video-lab` executable from each unpacked
[verified release](https://github.com/reikys/rattle-video-lab/releases).
Use a free, idle logical CPU allowed by your OS. New footage and hardware
will produce different numbers.

```sh
taskset -c YOUR_CPU python3 tools/bench-public-releases.py \
  local-960x540.i420 /absolute/path/to/ffmpeg ./fresh-results \
  alpha1/bin/rattle-video-lab alpha2/bin/rattle-video-lab \
  alpha3/bin/rattle-video-lab alpha4/bin/rattle-video-lab \
  alpha5/bin/rattle-video-lab
```
