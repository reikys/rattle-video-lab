# Padded 4K I420 to two NV12 previews

The installed alpha.18 executable achieved **1.34–1.42× the paired median
wall-time speed of the strongest tested FFmpeg 9.1 comparison**. This
reference is not a default command: it uses the same four frame partitions
and mapped input, pinned FFmpeg 9.1 libswscale, and optimized C for the
identical numeric gamma and NV12 packing. The fastest ordinary pinned
FFmpeg CLI configuration is recorded separately in the raw results.
All **80,640 timed output frames** matched by ordered file SHA-256, byte
count, and 120-frame count per job. ISS Earth was a separate previously
unused source in an independent run.

![Paired speed versus the strongest reference on five inputs, with bootstrap intervals.](assets/alpha18-padded-vs-ffmpeg.svg)

| Input | Strongest tested reference | Reference wall | Rattle wall | Paired speed (95% CI) | Rattle p95 | Rattle throughput |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Cloud | Partitioned libswscale, mmap | 0.346 s | 0.237 s | 1.42× [1.33, 1.50] | 0.326 s | 507 frames/s |
| Rhine | Partitioned libswscale, mmap | 0.359 s | 0.275 s | 1.41× [1.18, 1.70] | 0.392 s | 436 frames/s |
| 2160p Demo | Partitioned libswscale, mmap | 0.379 s | 0.271 s | 1.36× [1.13, 1.61] | 0.476 s | 443 frames/s |
| ISS Aurora | Partitioned libswscale, mmap | 0.329 s | 0.248 s | 1.37× [1.22, 1.47] | 0.394 s | 484 frames/s |
| ISS Earth | Partitioned libswscale, mmap | 0.335 s | 0.246 s | 1.34× [1.02, 1.41] | 0.502 s | 488 frames/s |

| Input | Rattle CPU s | Reference CPU s | Rattle p95 s | Reference p95 s | Peak RSS per process, MiB Rattle / reference | Rattle wall SD s |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cloud | 0.541 | 0.908 | 0.326 | 0.421 | 384 / 389 | 0.044 |
| Rhine | 0.663 | 0.968 | 0.392 | 0.589 | 384 / 389 | 0.064 |
| 2160p Demo | 0.651 | 1.016 | 0.476 | 0.594 | 384 / 389 | 0.101 |
| ISS Aurora | 0.630 | 0.872 | 0.394 | 0.428 | 384 / 389 | 0.082 |
| ISS Earth | 0.540 | 0.854 | 0.502 | 0.445 | 384 / 389 | 0.109 |

Paired ratios are the median of reference time divided by Rattle time
within each matched block, not the ratio of displayed raw medians. The
95% intervals are percentile bootstraps of 12 matched blocks; warmups are
excluded. Not every pair was faster; see all observations, including runs
with higher file-write costs. A worker maps only its assigned input range.
RSS can include resident file-backed mappings and is neither heap usage
nor concurrent process-tree peak. Each Rattle worker uses about 3.71 MiB
of private frame-buffer scratch.

## What was held equal

Linux x86-64-v3 / AVX2, AMD EPYC 7763 64-Core Processor, four pinned logical CPUs;
same warm/uncontrolled page cache and local filesystem. Each lane read
the same 1,592,524,800 bytes of 120 complete padded 4K CENTER I420 frames
(4096/2048/2048-byte rows), and wrote the same two durable, ordered
1080p/540p NV12 files with numeric gamma 0.8. The reported latency is
read-to-durable-output, not kernel-only. There is no demux, compressed
decode, audio, timestamp, encoding, transfer conversion, or GPU stage
in the timed work. The package was tested from fresh extraction and
rebuilt from clean source to the same archive SHA-256.

## Repeat the comparison

* [Exact input and expected output hashes](evidence/padded-alpha18/manifest.json)
* [Formal runs](evidence/padded-alpha18/formal-runs.jsonl) · [Independent runs](evidence/padded-alpha18/holdout-runs.jsonl) · [Summary and all matched ratios](evidence/padded-alpha18/summary.json)
* [Reference control source and build](tools/build-padded-alpha18-controls.sh) · [Replay driver](tools/replay-padded-alpha18.py) · [Pinned reference toolchain recipe](tools/build-reference-gamma-alpha17.sh)

Build pinned FFmpeg revision 74e4393595cf2b5857f0da925c4e0dd74ea306e5 with
NASM x86 assembly enabled; include the rawvideo decoder/encoder/demuxer/
muxer, file/pipe protocols, swscale, scale/format/lutyuv/split filters and
ffmpeg CLI. The old reference script is a source/configuration starting
point; the padded driver requires FFmpeg's rawvideo stride array option.
Build the two independent direct controls against the resulting configured
tree. Run the driver pinned to any four logical CPUs. It validates each
recorded padded input hash and expected output SHA before giving a
comparison. Its five replay lanes omit the prior private application's
diagnostic lane, so its block orders can differ from the archived six-lane
record. Rerunning with different hardware or storage may change timings.

```sh
bash tools/build-padded-alpha18-controls.sh /path/to/ffmpeg-build controls
taskset -c 2-5 python3 tools/replay-padded-alpha18.py   --ffmpeg-build /path/to/ffmpeg-build --controls controls   --package /path/to/extracted-alpha18 --media /path/to/padded-fixtures   --manifest evidence/padded-alpha18/manifest.json --clip cloud   --work new-replay
```

## Input provenance

* [Cloud timelapse](https://commons.wikimedia.org/wiki/File:Cloud_timelapse.webm), John Fowler, CC BY 2.0, and [Rhine-aerial 140426](https://commons.wikimedia.org/wiki/File:Rhine-aerial_140426.webm), Quahadi, CC BY-SA 3.0, use the media's 8-second segment start.
* [2160p Demo](https://commons.wikimedia.org/wiki/File:2160p_Demo_-_3840x2160_pixel_4k_Video_-_a_timelapse_project_by_Florian_Friedrich.webm), Florian Friedrich, CC BY 3.0, uses the 17-second segment start.
* [Aurora Australis as seen from ISS](https://science.nasa.gov/svs/aurora-australis-as-seen-from-iss/), NASA SVS #31281, uses the 22-second segment start.
* [4K Video from the ISS, April 2016](https://science.nasa.gov/svs/4k-video-from-the-iss-april-2016/), NASA SVS #30771, source file ISS_View_of_Planet_Earth_2160p.mp4, uses the 12-second segment start.

The first three fixtures are normalized 8-bit 4K H.264 intermediates before
raw derivation (24 fps, libx264 veryfast CRF 19, keyint 48, explicit CENTER
layout). The NASA inputs are explicitly LEFT-sited and were resampled to
CENTER with same-size bilinear chroma relocation outside timing, not
relabelled. For padded fixture generation copy active Y/U/V row bytes from
the packed 4K raw frame into stride slots 4096/2048/2048; the pad bytes in
plane j of frame i are all 0xA5 XOR ((i+17*j) mod 256).
Use the fixture and oracle hashes in the manifest to confirm the
exact normalized encodes and pixels. Only links and measurements are
published; this release does not distribute those source videos or imply
endorsement. The included one-frame runnable sample is synthetic.
