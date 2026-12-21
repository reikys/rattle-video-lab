# Overlapping 1080p batches vs optimized FFmpeg 9.1

Alpha.13 reads a local 4K H.264 clip, deduplicates overlapping preview
timestamps and atomically publishes two separate 1080p I420/PTS pairs.
Both reference families received the same union optimization: each decoded
the same 12 unique requested times and wrote the same two output sets.
The jobs requested nine times each, with six in common. Source frames and
PTS matched exactly in every successful verification run. This is a
preview operation, not a speed claim for general video processing.

![Paired FFmpeg/Rattle speedup with 95% intervals on the stated workloads](assets/alpha13-batch-vs-ffmpeg.svg)

| Clip | FFmpeg lane | FFmpeg / Rattle wall median (s) | FFmpeg / Rattle p95 (s) | Paired speedup (95% CI) |
|---|---|---:|---:|---:|
| London Timelapse | `stream31` | 10.02 / 6.21 | 12.00 / 7.37 | **1.63×** (1.52–1.73) |
| Rhine Falls · encode 2 | `group41` | 14.17 / 7.74 | 15.85 / 8.47 | **1.78×** (1.69–1.89) |

Speedup is the median of within-block FFmpeg/Rattle ratios; the displayed seconds are separate lane statistics. Same original pixels and source PTS were required on every run. This is a 4K H.264 preview batch, not transcoding or a broad claim.


## What was held constant

- Linux x86-64 AVX2, four logical AMD EPYC 7763 CPUs (affinity 2–5).
- Final Linux alpha.13 launcher SHA-256
  `156cd7e984a8c028142225bfbd18a3612d113c2485ff37c488aaa4669f210f02`.
  It uses the unchanged official Rattle O3 kernel with unproved specialization,
  and the unchanged pinned FFmpeg 9.1 MOV/H.264 runtime.
- 20-second progressive 3840×2160 8-bit H.264 Main, CFR24, by-test frozen
  MP4. LEFT chroma, limited-range BT.709; 1080p I420. Source timestamps in MP4
  1/12288 ticks. No lossy re-encode of the measured outputs.
- For each clip four FFmpeg settings were screened with the same two
  synced outputs. The two fastest valid screened candidates ran alongside
  Rattle in all six permutations twice, over 12 matched blocks after
  one warmup per lane. The smaller of the two paired Rattle speedups is
  used for the headline. FFmpeg’s alternate control remains in the raw results.
- Statistics are of wall time from input through both durable output folders.
  The paired ratio uses the median of the within-block FFmpeg/Rattle scores,
  with a 95% bootstrap interval. Individual wall medians and p95 values are
  not paired estimators. This comparison did not measure decode-only,
  encoder, CPU usage or process-tree peak memory.

## Sample and reproduction input

Try the same CLI structure on the small included sample:

```sh
printf 'first\t0/1,1/8,1/4\nsecond\t1/8,1/4,1/2\n' > requests.tsv
./bin/rvl-preview batch --input sample-left/clip.mp4 --manifest requests.tsv \
  --chroma left --output-dir batch-demo
find batch-demo -type f | sort
```

The expected summary is `{"ok":true,"jobs":2,"unique_frames":4,"decode_route":"cfr24"}`.
Each directory has three frames and a PTS manifest. For the benchmark, use
the exact 12 rational timestamps `1/3 + 31*j/20`, for `j = 0..11`.
The two sets are indices `0..8` and `3..11`; preserve their order. The sample
is a functionality check only and was not used for the timings.

The experiment only establishes a result for overlapping jobs in the
declared 1080p task. Nonoverlapping requests were verified for correctness,
not benchmarked for a speed claim. macOS, Windows, noncertified media,
transcoding, and unrelated filters are outside this result.

## Exact evidence

- **London Timelapse**, [manish ramrakhani / Wikimedia Commons](https://commons.wikimedia.org/wiki/File:London_Timelapse_4K.webm), CC BY 3.0. Original VP9 SHA-256 `cb8a92c0ef7845d7e0654c95c124795b20f55e5652abf9cf7bb15ebb334e8e9e`. The 480-frame derived test clip was GOP96, B-frames 2, x264 veryfast CRF19. Derived SHA-256 `18dc5d8e3c2513148d650b0d313e5a80984bf4819f070beb6876c5d24348290a`.
- **Rhine Falls (second encode)**, [Harry TheSea / Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Rheinfall_(Rhine_Falls).webm), CC BY 3.0. Original VP8 SHA-256 `cc7fda275f4cd6767407695e6291f23fffd182523c985175209dcae40d50d17d`. This separately frozen 480-frame derived test clip was GOP72, B-frames 3, x264 veryfast CRF19. Derived SHA-256 `0bd568517d07d3bcff81a8f4ec26130e863cf207db99f6ff09f7242c0f9636d8`. It is not the previous Rhine prototype’s encoded fixture or a replay of that result.

Both downloaded sources and derived media are excluded from the repository and package. Derivative metadata defines the benchmark input, rather than claiming source color fidelity. See [individual paired observations and screened controls](evidence/alpha13-batch/). To replay the observations, use the exact launcher and frozen fixture fingerprints; if locally encoding a derivative produces a different fingerprint, label it as a new validation fixture rather than reproducing the same timing.

Build the native launcher using [the batch launcher build](tools/sparse-preview/build-batch-launcher.sh); the pinned runtime and scanner must be siblings in the documented package layout. See [the input and runtime requirements](src/sparse-preview/BUILD.md).
