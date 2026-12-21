# Reproduce the single-output padded LEFT benchmark

The recording is [PilotStepUp from NASA's HyspIRI resources](https://science.nasa.gov/svs/hyspiri-resources/), NASA/Mike Agnew. Obtain the catalog's original 3840×2160 `Jan252017_PilotStepUp_4KRaw.mp4` directly. This repository does not redistribute the recording. The test uses exactly 72 successive source frames starting at 12 seconds, verifies source metadata and SHA-256, and creates deterministic padding plus an independent integer reference. Preparation is outside the measured job. This is a distinct unused recording from the same mission/credited videographer as one developer input, not a camera-diverse dataset.

Use the packaged Linux x86-64-v3 binary, Python 3 with NumPy, a C compiler, the configured shared FFmpeg 9.1 build from commit `74e4393595cf2b5857f0da925c4e0dd74ea306e5` with NASM/SIMD enabled, and trusted local storage with Linux durability support. The original command files and exact evidence are versioned in this repository. If your FFmpeg build needs an additional runtime library directory, pass its location via `--runtime-lib-dir` to the Python tools. Set `CORES` to exactly four permitted logical CPUs; use the same set for all lanes.

```sh
python3 tools/prepare-padded-left-1080.py \
  --ffmpeg-build "$FFMPEG_BUILD" --source "$ORIGINAL_MP4" --output fixture
bash tools/build-padded-left-1080-controls.sh "$FFMPEG_BUILD" controls

replay () {
  taskset -c "$CORES" python3 tools/replay-padded-left-1080.py \
    --ffmpeg-build "$FFMPEG_BUILD" --package "$EXTRACTED_RELEASE" \
    --controls controls --fixture fixture/holdout.4096-2048-2048.i420 \
    --fixture-manifest fixture/manifest.json --qualification qualified.json \
    --mode "$1" --work "$2"
}
replay qualify qualify-local
replay warm warm-local
replay cold cold-local
```

The optimized controls write the same 1080p LEFT NV12, not a different format or an extra 540p file. Direct FFmpeg variants exercise pinned libswscale with identical partition and durable file budgets, and the C comparator is independently optimized. Every timed output is verified byte for byte after the timer stops. The cold case requests eviction of only the input file's page cache and checks file-page residency; it is not a disk hardware-cache measurement. Each recorded packaged cohort contains 24 balanced paired blocks with a fixed random order and its reverse. Do not combine separate cache scenarios into one speedup.

To regenerate the published SVG and table from the committed run logs:

```sh
python3 tools/render-padded-left-1080.py rendered-benchmark
```
