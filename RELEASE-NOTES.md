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
