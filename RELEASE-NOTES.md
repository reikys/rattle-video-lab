## v0.1.0-alpha.10 · Bounded parallel 4K indexed previews

- Adds opt-in `--parallel 4` with checked IDR grouping, isolated decoding workers, and native Rattle slot writes. `--outputs 1080` selects a single 1080p output; existing default behavior remains.
- The exact Linux package demonstrated 1.41× (95% interval 1.37–1.51) on the preselected Ohio Falls Bridge clip vs. the faster tested parallel FFmpeg 9.1 configuration under four logical CPUs. Seven times, two raw outputs, exact bytes and PTS. See [the paired raw evidence](BENCHMARK-POOL-ALPHA10.md).
- This is Linux x86-64 AVX2 only, on trusted local immutable media. No transcoding or unverified platform claims.

## v0.1.0-alpha.9 · LEFT preview benchmark clarification

- The original 1.50–1.78× result compares sequential FFmpeg 9.1 accurate seeks.
- A later matched retest on the same four logical CPUs also evaluated bounded
  parallel FFmpeg seeks. Both selected pixel outputs and PTS agreed, but
  neither retest clip demonstrated a speed advantage over the faster parallel
  control. See the [comparison and reproducible results](BENCHMARK-INDEXED-LEFT.md).
- This is a documentation correction; the alpha.9 package and tag are unchanged.

## v0.1.0-alpha.6 · One-read 1080p and 540p from packed 4K CENTER I420

## v0.1.0-alpha.7 — indexed H.264 preview (Linux, experimental)

- Added the separate rvl-preview CLI for seven or other explicitly requested
  times in a supported local 4K CENTER H.264 MP4, with paired 1080p/540p
  raw outputs and exact PTS. Existing raw releases remain available.
- Packaged comparison against pinned FFmpeg 9.1 CLI: 1.40× and 1.59× on two
  native-4K camera sources, 12 balanced paired blocks per source and exact
  pixels/timestamps. This is a sparse-preview workflow, not a general
  transcoding or isolated-kernel claim.
- Linux x86-64 AVX2 only, trusted immutable local media, plus accompanying
  FFmpeg LGPL corresponding sources and Rattle notices.

See [usage and limits](SPARSE-PREVIEW.md) and the [benchmark](BENCHMARK-SPARSE-PREVIEW.md).

`rattle-pyramid` produces both raw CENTER I420 outputs in one pass. The
second output cascades two separately rounded 2×2 box operations. Both
use exact pinned FFmpeg 9.1 reference bytes. Across two independent
inputs, the package ran at **2.42–3.29×** on one logical CPU and
**1.36–1.46×** with a four-logical-CPU budget. The four-CPU Big Buck Bunny
case had a higher p95 despite a better median. [Full benchmark](BENCHMARK-RAW-PYRAMID.md).

Linux x86-64-v3, AVX2, glibc 2.34+, trusted paths and a new output
directory with `renameat2(RENAME_NOREPLACE)`. No compressed codecs,
native macOS/Windows, or application proof checking. Existing
NV12, LUT, CENTER, LEFT and dual-output modes remain.

## v0.1.0-alpha.5 · Exact raw 4K LEFT resize

The new `--box2-left` mode produces one 1080p LEFT I420 file from packed
4K limited-range BT.709 LEFT input, matching the pinned x86 FFmpeg 9.1
profile. The verified package was **2.17× (1.62–2.69) with one logical CPU**
and **1.34× (1.10–1.57) with a four-logical-CPU budget**, compared with the
fastest exact pilot route in each budget. Independent La Jolla Cove
fixture, 24 balanced exact pairs per budget. Warm input read through closed
raw output only; no H.264, NV12 conversion or encoding speed claim.

![Exact LEFT output and zero difference on the bundled synthetic sample](assets/raw-left-exact-example.svg)

The archive needs Linux x86-64-v3 (AVX2), glibc 2.34+, /proc and a
compatible writable filesystem. Linux only, no native macOS/Windows.
Existing CENTER, NV12, LUT and fan-out modes are unchanged. Native O3
Rattle build without application proof. No media decoder is bundled.
[Full protocol, actual chart and replay logs](BENCHMARK-RAW-LEFT.md)

---

## v0.1.0-alpha.4 · Exact 4K-to-1080p raw CENTER resize

This preview adds a native fixed-size `--box2-center` mode for packed
8-bit CENTER I420, from 3840×2160 to one 1920×1080 I420 file.
It is a raw-frame stage, not a codec or a complete FFmpeg replacement.

**Independent footage: 2.54× paired median speedup** over the selected
FFmpeg 9.1 route on *Cloud timelapse* (95% paired interval 2.26–2.69). All outputs were byte-identical across 24 pairs. Two labeled
development fixtures measured 2.52× and 2.62×. Each run processed 24
frames on one logical CPU of an AMD EPYC 7763. FFmpeg SIMD was enabled.
No H.264/MP4 decode or encode is included in this number.

The clean release package replay measured **2.11×** on the same independent
footage (95% interval 1.04–2.54), byte-identical in all 24 pairs. The chart
below retains the earlier candidate study, separately labeled.

![Verified file-to-file raw CENTER results with paired intervals](assets/raw-center-box.svg)

Built with the official Rattle toolchain at O3, without an application
proof. Tested against the fixed input/output shape above.
[Command, exact protocol, data and attribution](BENCHMARK-RAW-CENTER.md)

---

# Rattle Video Lab v0.1.0-alpha.3: faster raw gamma + NV12 on Linux

This preview adds an O3-compiled Rattle core for raw 8-bit video. It can
convert packed I420 to NV12, fuse a full-range luma lookup into that conversion,
and turn a single packed CENTER 4K read into full-size NV12 and half-size I420.
The standalone tools do not call or redistribute FFmpeg.

## Measured: gamma 0.8 + NV12 from raw file to raw file

| 120-frame fixture | Rattle O3 vs tuned FFmpeg 9.1 | Paired 95% interval |
| --- | ---: | ---: |
| Sintel, 854×480 | **2.28×** | 2.09–2.65× |
| MDN Flower, 960×540 | **2.10×** | 1.73–2.22× |

Both ran on the same single Linux CPU with 24 interleaved pairs per fixture.
Every output matched byte for byte. Timing includes warm input read and output
close, not decoding, encoding, fixture preparation, output hashing or fsync.
These numbers do not describe ordinary NV12 conversion or 4K fan-out.

## Install and verify

Use the Linux x86-64-v3 (AVX2) archive on a host with glibc 2.34 or later and
mounted /proc. Verify its SHA-256, then extract it and run the three README
examples. Keep executables together. Regular-file and fan-out outputs require
the filesystem features listed in the bundled README; existing outputs are
not overwritten. No FFmpeg, Rattle compiler or Git installation is required
to run the bundle.

The application was compiled with official upstream Rattle from source
(3237c1496bb7566637d2bacf51c67d8c984d4e56), optimized with O3 and built without
an application proof. This is an independent project, not an official
FFmpeg or Anthropic product. No compressed inputs, audio, timestamps, or
native macOS and Windows builds are included.
