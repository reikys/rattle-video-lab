# Reproduce the alpha.11 ISS dual-preview benchmark

The [benchmark](../../../BENCHMARK-POOL-ALPHA11.md) uses public NASA footage
only as a source and does not redistribute it. All timings are read through output sync and atomic publication. Use the release package's exact executables; report a separate
result if compiler, CPU, filesystem, settings, or input bytes differ.

1. Extract the Linux x86-64 AVX2 alpha.11 binary archive and verify its checksums.
2. Download the 2160p Earth Observations MP4 from the [NASA source page](https://science.nasa.gov/svs/4k-video-from-the-iss-april-2016/).
   Verify SHA-256 `7b32ed0d0f6402f2e4cb66343857b86b0863634f95d558ff3e3d0dbfc170299f`.
   The normalized benchmark uses the opening 20 seconds, including a short title.
3. Build FFmpeg 9.1 revision `74e4393595cf2b5857f0da925c4e0dd74ea306e5`
   with NASM/AVX2 and pthreads. Keep MOV/H.264/rawvideo, scale, split, select,
   the stats CLI and rawvideo output enabled. Use the same FFmpeg build for
   all timed comparators. Normalization used FFmpeg 7.1.6 with libx264.
4. Run from this tooling directory using absolute paths:

       bash reproduce.sh /path/to/ISS.mp4 /path/to/ffmpeg-9.1 /path/to/extracted-release /path/to/NEW_WORK

   The runner needs Linux, usable CPUs 2–5, Python 3.11+, `ffprobe`,
   `ffmpeg` for normalization, more than 1 GB of temporary disk, and
   trusted inputs. It refuses an existing work directory. It checks
   normalized digest, builds an independent frame-selection/resize oracle,
   screens four FFmpeg configurations without running Rattle, freezes the
   two fastest valid controls, and runs 12 interleaved blocks plus warmup.
   Each timed operation must write identical raw pixels and PTS and sync
   the output before timing stops. Report selected controls and the
   paired estimate and interval, not just a ratio of medians.
