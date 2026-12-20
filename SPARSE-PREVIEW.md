# Rattle Video Lab alpha.11 — indexed H.264 sparse previews

Experimental Linux x86-64 AVX2 component. This does not replace the alpha.6
raw-video tools; those remain available in their existing release. Sparse
preview reads a supported local MP4 and writes the first displayed frame at
or after each requested time as packed 1080p and 540p I420, preserving the selected siting, with
PTS in JSON. This is not full-frame H.264 conversion, encoding or audio
processing. Interlaced streams or frames detected during decoding are rejected;
no deinterlacing is performed. It uses bundled FFmpeg libraries for demuxing and decoding,
and native official O3 (linked unproved) Rattle to compute the pixel outputs.
No external FFmpeg executable or Python is needed.

    ./bin/rvl-preview --input clip.mp4 --times 21/100,11/5,541/100 --output-dir preview-out

For four bounded workers and both outputs (static AVC inputs with more than four eligible IDR groups can reuse workers; other supported inputs keep the original parallel worker layout):

    ./bin/rvl-preview --input clip.mp4 --times 21/100,11/5,541/100 --chroma left --parallel 4 --output-dir preview-parallel

Use `--outputs 1080` to produce only `out.1080` and `pts.json`. `--outputs dual` is the default. The two-output speed result does not apply to this option. See the [separate single-output benchmark](BENCHMARK-POOL-ALPHA10-SINGLE.md).

Input: one zero-origin seekable progressive 3840×2160 8-bit H.264 video stream in
MP4, immutable local file, validated closed IDR anchors. Default is CENTER.
Use --chroma left for effective LEFT with explicit BT.709 limited-range
frame and stream metadata. No chroma conversion or deinterlacing. Use nonnegative
NUM/DEN seconds; request ticks or selected frames cannot repeat. Expect
out.1080, out.540 and pts.json, published together to a new directory.
Use a trusted existing output parent on a Linux filesystem that supports
directory fsync and renameat2(RENAME_NOREPLACE), and have /proc mounted.
The component requires AVX2 and imports glibc symbols through 2.35;
execution was tested in the recorded Linux environment, not across all
distributions, macOS or Windows. Unsupported inputs are rejected. Exit 3
means files were committed but the stdout report could not be delivered.
Both modes bound memory, CPU and diagnostics. The parallel scanner and worker pool share a 90-second runtime watchdog, not a bound on all filesystem calls. Parallel mode additionally needs `close_range` (Linux 5.9 or compatible backport). This is defense in depth, not a hostile-media sandbox. No power-loss durability
or cleanup after uncatchable termination is promised.

Use the binary and corresponding-source assets together. The source asset
contains the exact pinned FFmpeg sources, LGPL license, build configuration
and reproduction steps for the shared libraries. Package notices include
Rattle licensing and attribution. This project is not affiliated with
FFmpeg and makes no blanket patent or platform-certification claim.

The output parent filesystem must support renameat2(RENAME_NOREPLACE) and
directory fsync. Four matching FFmpeg shared libraries are replaceable with
ABI-compatible builds. For notices covering vendored Rattle core code, see
licenses/THIRD-PARTY-NOTICES.txt.

## Offline synthetic self-check

    ./bin/rvl-preview --input sample/clip.mp4 --times 0/1,1/8,1/4,1/2 --output-dir smoke
    (cd smoke && sha256sum -c ../sample/expected.sha256)

The sample is a generated video pattern, not a timing fixture or native
footage. The previous alpha.7 published timing covers only progressive 4K inputs.
The LEFT profile is a scoped sparse-preview workflow, not a claim about
all H.264 processing.

For the LEFT verification command, see sample-left/README.md inside the release archive.

[Alpha.10 parallel benchmark](BENCHMARK-POOL-ALPHA10.md) ·
[Alpha.9 sequential and parallel baseline audit](BENCHMARK-INDEXED-LEFT.md) ·
[Earlier CENTER benchmark](BENCHMARK-SPARSE-PREVIEW.md).

