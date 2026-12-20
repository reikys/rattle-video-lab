# Raw 4K → 1080p CENTER I420 benchmark

The v0.1.0-alpha.4 **candidate** adds a fixed 2×2 box resize on tightly packed
8-bit CENTER I420. The luma and chroma planes are processed separately. Input
3840×2160, output 1920×1080; both declare CENTER. This mode cannot infer
siting in headerless input. It is not for LEFT or TOPLEFT input, padding,
other dimensions, an NV12 result, or compressed video.

```sh
./bin/rattle-video-lab --box2-center --width 3840 --height 2160 \
  --input cloud.i420 --output cloud-result.i420 --json
```

| Fixture | Role | FFmpeg median / p95 | Rattle median / p95 | Paired ratio (95% interval) |
|:--|:--|--:|--:|--:|
| Cloud timelapse | Independent holdout | 302.1 / 485.9 ms | 118.9 / 199.8 ms | **2.54×** (2.26–2.69) |
| Low motion | Development | 269.2 / 585.3 ms | 105.7 / 300.3 ms | 2.52× (2.39–2.70) |
| Higher motion | Development | 258.0 / 497.2 ms | 96.8 / 287.2 ms | 2.62× (2.45–3.25) |

The chart and table are not a result for H.264/MP4, gamma + NV12,
plain I420→NV12, or a complete decode-to-encode pipeline. No such speed
advantage follows from this experiment.

## Rebuilt alpha.4 package replay

A separate clean package replay on the same fixed clip used the exact
release-shaped Linux alpha.4 launcher and identical Rattle core. The median
paired ratio was **2.11× (95% interval 1.04–2.54)**. The exact baseline was F1.
FFmpeg/Rattle wall medians were 354.3/198.5 ms and p95 729.9/389.6 ms; median
CPU time 0.3509/0.1973 s and median peak RSS 122,920/17,408 KiB. All 24 pairs
matched frame count and bytes. Linux launcher SHA-256 `2dffa6bbfa44b1ed221c8d4be8244f7f1ae0630ef8e77fda3ee55c155e90994c`.
[Raw package replay records](evidence/raw-center/alpha4-package-replay.jsonl).
We retain both repetitions because wall time varied; the candidate chart is
not a packaged benchmark. Source selection and parameters were unchanged.

## Protocol

- Each run processes 24 frames, from prepared raw input read to new output
  close, with process startup and program exit in the wall time. Input
  pages were warmed. No codec runs in the timed region. Output hashes
  and byte counts are checked after timing.
- Both lanes and the controller were pinned to one logical AMD EPYC 7763 CPU
  (Linux CPU index 2). The reference was NASM/SIMD-enabled FFmpeg 9.1, commit
  `74e4393595cf2b5857f0da925c4e0dd74ea306e5`, executable SHA-256
  `bdde9eddd1ab9306841f5234677356d9847389987c0c6c4b37518e5acbf81854`.
- FFmpeg route F0: `scale=1920:1080:flags=area:in_chroma_loc=center:out_chroma_loc=center`;
  F1 appends `:threads=1`. Both use rawvideo I420 input/output and
  `-threads:v 1` on the output. Select the lower median of six interleaved
  pilot trials for each route per fixture before the 24 paired trials.
  F0 won on low motion, F1 on the higher-motion and independent fixtures.
- The ratio is the median of per-pair FFmpeg time ÷ Rattle time. There are
  12 trials with each starting order. The 95% interval uses 10,000 paired
  resamples stratified by starting order (seed 1220). In all 24 pairs per
  fixture, both outputs were 74,649,600 bytes and matched the reference SHA-256.
- Official Rattle toolchain O3; the application was built without proof.
  These records concern tested candidate executables only; they are not
  an independently downloaded release-artifact measurement. Tested launcher
  SHA-256: `1e46caf69b06c4fa2ccdce7ed9ecf323e577f7f1d8ea6e7eba11e6a1e8983833`;
  Rattle core SHA-256: `f85d312b965345a5c85f601362b63facc74c8504a255c0f8086605b2fa8c0e65`.
- [Timing and hashes](evidence/raw-center/runs.csv) · [Pilot lanes](evidence/raw-center/selected.json)
  · [Statistics](evidence/raw-center/summary.json). Run `python3 tools/render-center.py`
  to verify the paired ratios, intervals and wall statistics from the
  included measurements and regenerate the SVG without timing new runs.

## Independent fixture and credit

[Cloud timelapse](https://commons.wikimedia.org/wiki/File:Cloud_timelapse.webm)
by **John Fowler (away)**, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/).
The source entry says it was shot in 8K and downsized to 4K. The Commons
original is VP8 WebM, 3840×2160. Source SHA-256:
`a9d1201aec3cef2cc2d25b6fa861c63cb6fbc29b87f19fa6d264c3eaa73136e4`.

Before any timing, take display-order frames 120–143 inclusive (zero-based).
Source chroma siting is unspecified; for fixture construction, assume LEFT
and **resample** to CENTER with zscale bilinear chroma filtering at unchanged
luma dimensions. This is a disclosed preparation convention, not an inference
about the original camera; it does not silently relabel the input. The
prepared 298,598,400-byte input and expected 74,649,600-byte output are pinned:

```text
f9dbfc6b944768045bb117a8c7e80788377d14a57a9121664f8f183205525234  cloud.i420
815ffe13acfae1c0735aa8dda6c11a045d5df26082a0a0c21a7021d8b2b2dede  cloud.golden.i420
```

Preparation used FFmpeg 7.1.6-0+deb13u1 with libzimg (SHA-256
`51ed6e2755d9e0a99607670e0783784be02bde417c933e7fc41ec5693b450983`).
The measurement itself used the separately pinned FFmpeg 9.1 above.

```sh
ffmpeg -nostdin -hide_banner -loglevel error -n -threads:v 1 -i Cloud_timelapse.webm \
  -map 0:v:0 -an -sn -dn \
  -vf 'select=between(n\,120\,143),zscale=w=3840:h=2160:filter=bilinear:chromalin=left:chromal=center' \
  -fps_mode passthrough -frames:v 24 -c:v rawvideo -threads:v 1 -pix_fmt yuv420p -f rawvideo cloud.i420
```

The original and prepared videos are not bundled. The README shows a
credited still excerpt and pixel crops. To regenerate that visual from the
same raw input and two matched outputs, use Python Pillow and
`tools/render-center-demo.py`.

On GNU/Linux, run the pinned whole-file reproducibility protocol on a logical
CPU actually available in your affinity mask. Do not run other timed work
on that CPU.

```sh
python3 tools/bench-raw-center-4k.py --input cloud.i420 \
  --ffmpeg /path/to/pinned-ffmpeg --launcher /path/to/bin/rattle-video-lab \
  --work-dir /path/to/existing-work-directory --cpu 2 > local-center.jsonl
```

The measured Rattle computation is not an FFmpeg wrapper; the standalone
package does not call or bundle FFmpeg. The input preparation and reference
comparison do use FFmpeg. Output verification runs outside measurements.
