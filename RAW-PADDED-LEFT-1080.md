# Convert padded 4K LEFT I420 to one 1080p NV12 file

Use `--half-only` when a Linux preprocessing job needs the 1920×1080 output but not the 960×540 companion. The default two-resolution operation is unchanged. This is a native Rattle O3 pixel path with a Linux C launcher, compiled without a formal proof.

**Input contract:** 1–240 complete 3840×2160 8-bit I420 frames, Y/U/V strides of 4096/2048/2048 bytes, caller-verified LEFT chroma siting. Raw files do not carry chroma metadata or timestamps. This mode does not accept compressed input, CENTER input, tightly packed planes, gamma remapping, audio, or other dimensions. It does not change color matrix/range. Supported runtime: Linux x86-64-v3 (AVX2), glibc 2.34+, trusted local, no-symlink paths and a filesystem that supports the required Linux atomic directory operations and syncing. macOS and Windows are unverified and not supported by this binary.

## Try the verified sample from the extracted archive

```sh
./bin/rattle-pyramid-nv12 --input sample/one-4k-left-padded.i420 \
  --output-dir out-left-1080 --padded-i420 --chroma-left --half-only --json
(cd out-left-1080 && sha256sum --strict -c ../sample/left-1080-expected.sha256)
```

Expect exit 0, one 3,110,400-byte file named `half-1920x1080.nv12`, and JSON containing `"status":"ok"`, `"output_committed":true`, `"frames":1`, and `"quarter":null`. Runtime is measured and will vary. No 540p file is created.

## Process a 4K input with a known layout

```sh
./bin/rattle-pyramid-nv12 --input "$INPUT_4K_LEFT_PADDED" \
  --output-dir out-4k --padded-i420 --chroma-left --half-only --json
```

## Process two inputs noninteractively

```sh
for job in clip-a clip-b; do
  ./bin/rattle-pyramid-nv12 --input "$job.i420" --output-dir "$job-1080" \
    --padded-i420 --chroma-left --half-only --json || exit "$?"
done
```

Set the input paths to actual files meeting the contract. Each job publishes to a fresh directory and will not overwrite. A successful JSON report is emitted to stdout; raw video is written only to its named file. On failure, use the process exit code and `error.code`. If the JSON shows an output was committed but the final directory sync failed, inspect it before retrying; do not overwrite it. Verify expected size or a known digest before downstream use.

The measured performance scope is padded raw input through durable raw output. It excludes decompression, decoding, encoding and muxing. Cold-cache and warm-cache cases are separate, and a raw transformation result does not predict a compressed pipeline.
