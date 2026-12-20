# Indexed LEFT evidence

These observations cover the exact alpha.9 Linux archive, not the earlier
LEFT-only prototype. Each camera subdirectory contains raw observation
records, a summary and a frozen tool manifest. Run order was balanced across
the three lanes in six permutations, twice each, after one warm-up for
each lane. Each observation hashes both outputs and validates rational
presentation timestamps. There are no video clips in this evidence folder.

- Hardware: AMD EPYC 7763 guest, logical CPUs 2–5 fixed for all lanes.
- Request: 21/100, 11/5, 541/100, 46/5, 59/5, 801/50 and 92/5 s;
  comparison covers read/open through completed synced files.
- Camera source URLs, authors, license and derived input hashes:
  [benchmark report](../../BENCHMARK-INDEXED-LEFT.md).
- The frames remain packed raw I420 LEFT. Audio, encoding cost, wider color
  profiles and non-Linux platforms are outside this comparison.

To reproduce the normalized inputs, download the original camera media
from the linked source and use
[normalize-left-fixture.sh](../../tools/sparse-preview/normalize-left-fixture.sh)
with FFmpeg 7.1.6 (libx264 and zscale included). Use source mode LEFT for
Leopard and Falls. For Jasper use the documented VP9 co-located default,
followed by explicit resampling to LEFT. Verify the output SHA-256 before
using the stored reference timings.

The timed native optimized FFmpeg CLI used revision
74e4393595cf2b5857f0da925c4e0dd74ea306e5, NASM, native x86 assembly,
AVX2, pthreads, and normal optimized build flags. An equivalent feature
configuration from that source is:

    ./configure --x86asmexe=nasm --disable-autodetect --disable-doc       --disable-network --disable-everything --disable-ffplay --disable-ffprobe       --enable-ffmpeg --enable-swscale --enable-decoder=h264,rawvideo,wrapped_avframe       --enable-encoder=rawvideo,wrapped_avframe --enable-demuxer=mov,rawvideo,h264       --enable-parser=h264 --enable-muxer=null,rawvideo,framemd5       --enable-filter=scale,format,null,split --enable-protocol=file,pipe
    make -j4 ffmpeg

The pinned CLI and the [accurate seek and PTS capture script](../../tools/sparse-preview/left-fast-seek.py)
use the same LEFT AREA cascade for both decoder configurations. For example,
with a normalized fixture:

    taskset -c 2-5 python3 tools/sparse-preview/left-fast-seek.py       --ffmpeg ./ffmpeg --input fixture.mp4 --dec 4 --sw 2 --graph 1 --output ff-run
    taskset -c 2-5 ./bin/rvl-preview --input fixture.mp4 --chroma left       --times 21/100,11/5,541/100,46/5,59/5,801/50,92/5 --output-dir rvl-run
    cmp ff-run/out.1080 rvl-run/out.1080
    cmp ff-run/out.540 rvl-run/out.540

The reference-lane wrapper publishes into a new unique result directory
after syncing output files and its stage directory. The public single-run
script exposes the unsummarized comparator for checking the output.
The independent oracle uses sequential H.264 decode, rational selection
and a separate FFmpeg CLI two-stage LEFT filter pass. Exact package
probe and version checks are recorded alongside final result hashes.
