# Rattle Video Lab alpha.8 — indexed H.264 sparse previews

Experimental Linux x86-64 AVX2 component. This does not replace the alpha.6
raw-video tools; those remain available in their existing release. Sparse
preview reads a supported local MP4 and writes the first displayed frame at
or after each requested time as packed 1080p and 540p CENTER I420, with
PTS in JSON. This is not full-frame H.264 conversion, encoding or audio
processing. It uses bundled FFmpeg libraries for demuxing and decoding,
and native official O3 (linked unproved) Rattle to compute the pixel outputs.
No external FFmpeg executable or Python is needed. Interlaced streams or
frames detected during decoding are rejected. No deinterlacing is performed.
The published alpha.7 performance study was limited to progressive inputs;
this corrective release makes no new performance claim.

    ./bin/rvl-preview --input clip.mp4 --times 21/100,11/5,541/100 --output-dir preview-out

Input: one zero-origin seekable progressive 3840×2160 8-bit CENTER H.264 video stream in
MP4, immutable local file, validated closed IDR anchors. Use nonnegative
NUM/DEN seconds; request ticks or selected frames cannot repeat. Expect
out.1080, out.540 and pts.json, published together to a new directory.
Use a trusted existing output parent on a Linux filesystem that supports
directory fsync and renameat2(RENAME_NOREPLACE), and have /proc mounted.
The component requires AVX2 and imports glibc symbols through 2.35;
execution was tested in the recorded Linux environment, not across all
distributions, macOS or Windows. Unsupported inputs are rejected. Exit 3
means files were committed but the stdout report could not be delivered.
The process uses memory, CPU, 90-second wall, and 64 KiB diagnostic limits;
it is defense in depth, not a hostile-media sandbox. No power-loss durability
or cleanup after uncatchable termination is promised.

Use the binary and corresponding-source assets together. The source asset
contains the exact pinned FFmpeg sources, LGPL license, build configuration
and reproduction steps for the shared libraries. Package notices include
Rattle licensing and attribution. This project is not affiliated with
FFmpeg and makes no blanket patent or platform-certification claim.

## Verify the included synthetic sample

    ./bin/rvl-preview --input sample/clip.mp4 --times 0/1,1/8,1/4,1/2 --output-dir smoke
    (cd smoke && sha256sum -c ../sample/expected.sha256)
