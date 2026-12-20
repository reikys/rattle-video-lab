# Raw gamma + NV12 benchmark protocol

For the separate no-LUT task, see the [plain I420-to-NV12 audit](BENCHMARK-PLAIN-NV12.md).

- [Sintel summary](evidence/sintel/summary.json) and [individual runs](evidence/sintel/runs.csv).
- [Flower summary](evidence/flower/summary.json) and [individual runs](evidence/flower/runs.csv).
- Source footage: [Sintel trailer (W3C-hosted media sample)](https://media.w3.org/2010/05/sintel/trailer.mp4) and [MDN Flower](https://github.com/mdn/shared-assets/blob/main/videos/flower.mp4). Footage and prepared media are not distributed here. The summary JSON files pin the prepared input and output SHA-256 hashes.
- Take 120 frames of packed 8-bit I420 per fixture. Normalize to full range
  before testing. Flower uses SMPTE170M tags; Sintel's unspecified input
  range is treated as limited during preparation, then normalized to full
  range and tagged BT.709. These are fixture declarations, not transfer
  conversions during the measured task.
- At runtime the LUT is `round(255 × (Y/255)^0.8)` (half up); U and V values
  are unchanged and interleaved. The pinned FFmpeg route uses the same
  integer-valued luma expression and outputs raw NV12. Flower used explicit
  `format=nv12`; Sintel used `-pix_fmt nv12` without an explicit format
  filter. The corresponding summary files include each route's pilot runs.
- Both programs were restricted to one logical CPU (Linux CPU index 7).
  Warm-up and route-pilot runs are not in the reported 24 timed pairs.
  The order alternates by pair. Timing includes process launch, cached
  raw input read, and output close. It does not include fixture preparation,
  post-run hashing, or an explicit storage flush. No decode/encode claim.
- Pair FFmpeg time divided by Rattle time within each timed pair. Report
  its median and percentile interval from 20,000 paired resamples with
  seed 122038. Absolute p95 uses nearest rank.
- Rebuild the SVG and verify recorded hash fields, medians, p95, and
  paired bootstrap from the archived rows with `python3 tools/render-raw-gamma.py`.
  This is evidence replay, not fresh measurement on another machine.

## Measure again on Linux

Use Python 3.11 or later, a filesystem that supports the packaged CLI's
atomic file writes, a tested Linux x86-64-v3 Rattle candidate (keep its native
core beside the CLI), and an optimized FFmpeg 9.1 build from commit
`74e4393595cf2b5857f0da925c4e0dd74ea306e5`. Leave x86 assembly, SIMD, and
pthreads enabled and have NASM available at build time. Keep the MOV and
rawvideo demuxers, H.264 and rawvideo decoders, rawvideo encoder/muxer,
libswscale, `scale`, `format`, `lut`, and filesystem access. The recorded
FFmpeg binary SHA-256 was
`e454a8806b3ccaf7765861761cfd88e930e36eed69221721cced11607468ad81`.
An independently built binary can differ; its SHA-256 and version are
recorded. `--allow-compatible-ffmpeg` permits a 9.1 build without the pinned
version stamp, not different pixels. Report that result as a separate build.

Fetch the original clips locally (these files are not in this repository).
The [W3C demo](https://www.w3.org/2010/05/video/mediaevents.html) identifies its
Sintel MP4 source. Accept only the exact digests listed below.

```sh
curl -fL https://media.w3.org/2010/05/sintel/trailer.mp4 -o sintel.mp4
curl -fL https://raw.githubusercontent.com/mdn/shared-assets/main/videos/flower.mp4 -o flower.mp4
sha256sum -c <<'SUMS'
b670602fa00934ca27c4351bb0efe7ea7a07fae57284e44226025eeed7c51254  sintel.mp4
0cd83d944a6ca7822b4a8306cecc60a36e859b041f6702c6a1ad9ead78924451  flower.mp4
SUMS
```

Set `FFMPEG` and `RVL` to the local FFmpeg and Rattle CLI executables.
Choose the same available logical CPU for both clips with `--cpu`, or omit
it to use the first CPU allowed by the current Linux affinity mask. Use
new output directories on the same benchmark filesystem and avoid competing
work on that CPU.

```sh
python3 tools/bench-raw-gamma.py sintel --media sintel.mp4 --ffmpeg "$FFMPEG" --rattle "$RVL" --out measure-sintel
python3 tools/bench-raw-gamma.py flower --media flower.mp4 --ffmpeg "$FFMPEG" --rattle "$RVL" --out measure-flower
```

The runner prepares the exact first 120 raw frames before measurement with
one decode and filter thread and
`scale=in_range=tv:out_range=pc,format=yuv420p`. It verifies the input media
hash, prepared raw size and hash, the numeric LUT hash, and an independent
expected NV12 hash. It warms both FFmpeg routes and Rattle, chooses a route
from four pilot runs per FFmpeg route, then runs 24 alternating pairs.
Every timed output is checked for frame count (Rattle JSON), byte length
and digest (all lanes) outside the timer. Results are new `runs.csv` and
`summary.json` files; media and scratch files are not packaged.
For a quick parity-only check, append `--smoke` and use a new output
directory. It tests one frame through each lane and writes no measured
results.

**H.264 is preparation only.** No compressed decode work is included in the
timings even though the source downloads are MP4. This runner does not test
a hosted H.264 path, container processing, or the formal H.264 speed goal.
