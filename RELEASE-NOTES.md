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
