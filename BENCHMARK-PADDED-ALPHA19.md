# Padded 4K I420 to dual NV12 without luma remapping

The installed alpha.19 tool was **1.39–1.51×** the paired median wall-time
speed of the strongest tested FFmpeg 9.1 reference. Both paths use four
logical CPUs and process the same fixed padded input. The strongest
reference partitions the source into the same four frame ranges, uses the
same mapped input backend, and runs pinned libswscale with optimized C
NV12 packing. No luma gamma or other code-value remapping is applied on
any measured path. The exact resize and rounding still change pixels
according to the intended box operations; this is not identity resizing.

All **59,520 timed output frames** matched exact expected ordered bytes.
The independent ISS Earth replay used previously untimed footage from
26 s, rather than the 12 s gamma-on segment used in alpha.18. Its paired
95% interval was 1.10–1.84×.

![Padded raw no-gamma paired file-to-file speed versus the strongest tested reference.](assets/alpha19-padded-plain-vs-ffmpeg.svg)

| Input | Strongest tested reference | Reference wall | Rattle wall | Paired speed (95% CI) | Rattle p95 | Rattle throughput |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Cloud | Partitioned libswscale, mmap | 0.306 s | 0.202 s | 1.49× [1.45, 1.77] | 0.268 s | 595 frames/s |
| Rhine | Partitioned libswscale, mmap | 0.331 s | 0.208 s | 1.51× [1.14, 1.86] | 0.446 s | 576 frames/s |
| 2160p Demo | Partitioned libswscale, mmap | 0.320 s | 0.213 s | 1.39× [1.24, 2.02] | 0.438 s | 563 frames/s |
| ISS Aurora | Partitioned libswscale, mmap | 0.290 s | 0.206 s | 1.47× [1.27, 1.82] | 0.463 s | 584 frames/s |
| ISS Earth later | Partitioned libswscale, mmap | 0.303 s | 0.207 s | 1.51× [1.10, 1.84] | 0.408 s | 579 frames/s |

| Input | Rattle CPU s | Reference CPU s | Rattle p95 s | Reference p95 s | Peak RSS per process, MiB Rattle / reference | Rattle wall SD s |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cloud | 0.434 | 0.809 | 0.268 | 0.510 | 384 / 389 | 0.034 |
| Rhine | 0.460 | 0.814 | 0.446 | 0.454 | 384 / 389 | 0.109 |
| 2160p Demo | 0.494 | 0.781 | 0.438 | 0.520 | 384 / 389 | 0.120 |
| ISS Aurora | 0.426 | 0.711 | 0.463 | 0.477 | 384 / 389 | 0.139 |
| ISS Earth later | 0.396 | 0.752 | 0.408 | 0.454 | 384 / 389 | 0.092 |

## Scope and method

Linux x86-64-v3 / AVX2, AMD EPYC 7763 64-Core Processor, four shared logical CPUs,
local filesystem, and warm/uncontrolled page cache. Read 120 complete
4K CENTER I420 frames at 4096/2048/2048-byte Y/U/V strides. Write both
1080p and 540p packed NV12 outputs, then synchronize and publish them.
The second box rounds again after the first box. This is file-to-file
preprocessing, not a filter-only time, compressed decode/encode,
an alpha.18 gamma-on comparison, or a macOS/Windows result.

The point estimate is the median of paired baseline time divided by Rattle
time; it need not equal a ratio of the shown latency medians. Confidence
intervals use a paired percentile bootstrap: 10 balanced blocks per
development clip, 12 for the separate replay, with warmup rows excluded.
Reported RSS is the peak of a process; mapped input can contribute
file-backed pages, so it is not heap memory or total peak across workers.
No conclusion is drawn from slower outliers alone; the raw rows retain
all outcomes.

## Data and replay

[Manifest and exact SHA-256 values](evidence/padded-alpha19/manifest.json) ·
[Formal results](evidence/padded-alpha19/formal-runs.jsonl) ·
[Separate replay](evidence/padded-alpha19/holdout-runs.jsonl) ·
[All comparator results](evidence/padded-alpha19/summary.json)

Use the pinned NASM-enabled FFmpeg 9.1 build at revision
74e4393595cf2b5857f0da925c4e0dd74ea306e5 with rawvideo and libswscale
enabled. [Build the equivalent C reference](tools/build-padded-alpha19-controls.sh)
and run the [verified replay driver](tools/replay-padded-alpha19.py)
against exact prepared inputs. The five-lane replay can use 10 or 15
balanced blocks; it is not identical to the four-lane independent order.

```sh
bash tools/build-padded-alpha19-controls.sh /path/to/ffmpeg-build controls
taskset -c 2-5 python3 tools/replay-padded-alpha19.py   --ffmpeg-build /path/to/ffmpeg-build --controls controls   --package /path/to/extracted-alpha19 --media /path/to/padded-fixtures   --manifest evidence/padded-alpha19/manifest.json --clip cloud   --blocks 10 --work new-replay
```

The four development scenes and padding recipe match the source descriptions
in [the alpha.18 benchmark](BENCHMARK-PADDED-ALPHA18.md), but this alpha.19
benchmark's outputs omit gamma. For the independent no-gamma check, the
predeclared [Beach Seaweed primary](https://commons.wikimedia.org/wiki/File:Beach_Seaweed_1_2018-06-17.webm)
was excluded before timing because its original file did not establish
the required chroma siting and progressive metadata. The fixed fallback
was [NASA SVS ISS View of Planet Earth](https://science.nasa.gov/svs/4k-video-from-the-iss-april-2016/) at 26 s. The
input's explicit LEFT layout was resampled to CENTER before timing,
and these frames were not used to tune the no-gamma mode. This is a
separate segment of an already-known source, not a new source asset.
Original media are not redistributed.
