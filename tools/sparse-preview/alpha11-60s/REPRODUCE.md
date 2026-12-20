# Replay the two 60-second CENTER workloads

Start with the same [released alpha.11 Linux x86-64 AVX2 archive](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.11). Verify its outer SHA256SUMS and all inner checksums. Use a new working directory and a trusted, immutable input. The published test used CPUs 2–5 on AMD EPYC 7763 and Linux user-network namespacing, no accelerator. This is a local reproducibility script, not a setup action that publishes anything.

1. Copy this tooling directory to a writable workspace. Download the [NASA SVS 4K May 2024 video](https://svs.gsfc.nasa.gov/14593/) using its published 328.8 MB 2160p MP4 entry. Use no source media from this repository and don't redistribute it.
2. Prepare the separate FFmpeg 9.1 CLI built at FFmpeg commit 74e4393595cf2b5857f0da925c4e0dd74ea306e5 with NASM/AVX2 and pthreads. Enable MOV/H.264/rawvideo, scale, split, select, and a rawvideo muxer. Use FFmpeg 7.1.6 with zscale (libzimg) and libx264 for fixture normalization; ffprobe must be available.
3. Run the local scripts in the copied directory with absolute paths:

       bash reproduce.sh /path/to/NASA.mp4 /path/to/pinned/ffmpeg /path/to/extracted/alpha.11

   The workload makes a 4K24 progressive limited BT.709 CENTER clip of exactly 60 seconds sampled from 8 through 68 seconds, writes an independent selection/resize oracle, and freezes the strongest valid two FFmpeg strategies separately before each 12-block comparison. Late-seven streaming starts at the first request. Film normalization and oracle creation are not timed. The frozen reference insists on the exact clip SHA so that a changed normalization does not silently become a new speed claim. Re-use of the working directory is refused. Outputs and raw benchmark notes stay local.

The generated local freeze.json contains absolute caller paths and is not public evidence.
