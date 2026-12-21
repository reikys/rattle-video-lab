# LEFT padded 4K to dual NV12

The installed alpha.20 binary was **1.54–2.06×** the paired median speed of
the strongest tested FFmpeg 9.1 reference: both operations read the same
padded input and durably publish the same two sets of frames. All
**51,840 timed output frames matched byte for byte**. The separately
predeclared and previously unused Lucy launch-preparation source reproduced
**1.55× [1.49, 1.80]**. The independently implemented
expected output uses two rounds of LEFT/LEFT x86 AREA rounding.

![LEFT padded input: paired file-to-file speed relative to FFmpeg.](assets/alpha20-padded-left-vs-ffmpeg.svg)

| Clip | Strongest tested FFmpeg 9.1 | FFmpeg wall | Rattle wall | Paired speed (95% CI) | Rattle p95 | Processing rate |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| ISS Earth | libswscale mmap 4×1 | 0.236 s | 0.123 s | 2.06× [1.58, 2.14] | 0.339 s | 778 frames/s |
| ISS Aurora | libswscale mmap 4×1 | 0.244 s | 0.146 s | 1.54× [1.40, 1.93] | 0.192 s | 658 frames/s |
| Earth Day | libswscale mmap 4×1 | 0.232 s | 0.136 s | 1.98× [1.62, 2.44] | 0.170 s | 706 frames/s |
| Lucy | libswscale mmap 4×1 | 0.169 s | 0.090 s | 1.55× [1.49, 1.80] | 0.337 s | 800 frames/s |

| Clip | Rattle CPU s | FFmpeg CPU s | Rattle p95 s | FFmpeg p95 s | Peak process RSS MiB (R / FF) | Wall SD s (R / FF) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| ISS Earth | 0.307 | 0.633 | 0.339 | 0.495 | 308 / 313 | 0.065 / 0.079 |
| ISS Aurora | 0.319 | 0.628 | 0.192 | 0.578 | 308 / 313 | 0.026 / 0.100 |
| Earth Day | 0.271 | 0.648 | 0.170 | 0.510 | 308 / 313 | 0.020 / 0.117 |
| Lucy | 0.206 | 0.448 | 0.337 | 0.214 | 232 / 237 | 0.072 / 0.027 |

The point is the median of per-block FFmpeg time divided by Rattle time,
not the ratio of the two latency medians. Intervals are paired percentile
bootstraps, 30,000 draws over 12 order-balanced blocks per source. p95
uses a nearest-rank sample percentile. CPU sums user and system time; RSS
is largest single-process peak, including mapped pages, not whole-tree
peak or heap. All original timed records, including slower individual
runs, are in [runs.jsonl](evidence/padded-alpha20/runs.jsonl). The independent Lucy clip had a slower
Rattle p95 (0.337 s vs 0.214 s). With 12 timed repetitions,
this nearest-rank p95 is the maximum observed run; the stated benefit is
paired median wall time, not a guarantee of faster tail latency.

## Conditions

One Linux x86-64-v3 AMD EPYC 7763 environment, four shared logical CPUs,
same local storage/durability and warm, not controlled-cold, page cache.
Source per run: 96 consecutive development or 72 independent-holdout 3840×2160 8-bit I420 frames with explicit LEFT
siting before decoding, at 4096/2048/2048-byte strides. Both cases write
1920×1080 and 960×540 packed NV12, without luma gamma or a color conversion.
The reference sets the same color range on input and output; this does not
assert tags for the original Aurora footage. No H.264 decode/encode, no
hardware acceleration or other platform claims. Output is not constrained
to a regenerated visualization: both full binary streams are compared.

Controls use pinned FFmpeg 9.1, commit
`74e4393595cf2b5857f0da925c4e0dd74ea306e5` with NASM, AREA and frame API:
four 1-thread mmap partitions, four 1-thread pread partitions, two
2-thread mmap partitions, one 4-thread mmap partition, and an ordinary
exact LEFT CLI graph with scale threads and filter-graph scheduling.
The strongest conservative baseline per clip has the smallest paired
speed estimate. This tests the faster equivalent frame API configuration
rather than promoting the weaker ordinary-CLI ratio.

## Prepare and replay

No original media are redistributed. Public source files used privately:
[ISS View of Planet Earth](https://science.nasa.gov/svs/4k-video-from-the-iss-april-2016/)
at 40 s, [Aurora Australis](https://science.nasa.gov/svs/aurora-australis-as-seen-from-iss/)
at 38 s and
[10Mbps Earth Day 4K video](https://science.nasa.gov/svs/seeing-earth-as-only-nasa-can/)
at 18 s. The separate holdout was real photographed footage in the [Lucy Launch Trailer](https://science.nasa.gov/svs/lucy-launch-trailer/) at 10 s. Use a pinned source decoder without color or FPS conversion;
[manifest](evidence/padded-alpha20/manifest.json) pins original and packed
decode hashes, exact padded source hashes and expected output hashes. The
[preparation script](tools/prepare-padded-alpha20.py) builds those files
with deterministic poison padding. FFmpeg media are only used to prepare
test inputs, not by the standalone tool.

```sh
bash tools/build-padded-alpha20-controls.sh /path/to/pinned-ffmpeg-build controls
taskset -c 2-5 python3 tools/replay-padded-alpha20.py \
  --ffmpeg-build /path/to/pinned-ffmpeg-build --package /path/to/extracted-alpha20 \
  --controls controls --media /path/to/padded-fixtures \
  --manifest evidence/padded-alpha20/manifest.json --clip lucy --work new-replay
```

The [sample guide](RAW-PADDED-LEFT.md) uses the synthetic package sample
and expected checksums, independently of the external assets. The
[figure generator](tools/render-padded-alpha20.py) uses the original raw
observations and summary rather than hand-entered scores.
Benchmark setup uses Python 3 with NumPy. To reproduce the fixed raw files, pass the four exact original downloaded videos (their expected hashes are checked before decoding). Use a clean output directory with several GB free:

```sh
python3 tools/prepare-padded-alpha20.py --ffmpeg-build /path/to/pinned-ffmpeg-build \
  --manifest evidence/padded-alpha20/manifest.json --output padded-fixtures \
  --iss /path/to/ISS-4K.mp4 --aurora /path/to/aurora-4K.mp4 \
  --earthday /path/to/10Mbps-Earthday.mp4 --lucy /path/to/13967_LUCYLAUNCHTRAILER.mp4
```

Use `--verify-only` to regenerate and verify the data without retaining the raw streams. The pinned input preparation is outside measured jobs.
