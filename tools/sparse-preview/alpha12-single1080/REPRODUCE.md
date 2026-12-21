# Replay one 1080p output at 32 timestamps

This experiment uses the same normalized 60-second SDO source and 32 timestamps as the [earlier dual-output replay](../alpha11-60s/REPRODUCE.md). Confirm the input SHA from the evidence. No source or derived footage is distributed. Use a trusted local immutable input, separate new output directory, and the published alpha.12 Linux x86-64 AVX2 archive verified against its checksums.

Build the comparator from pinned FFmpeg 9.1 commit `74e4393595cf2b5857f0da925c4e0dd74ea306e5` with NASM 2.16.03, GCC 14, pthreads, MOV/H.264 and rawvideo support, and the select/scale filters. The `select` filter is required for this standalone CLI comparator even if the LGPL runtime package does not require it. The commands below assume `/path/to/ffmpeg` already runs with its matching shared libraries. See the exact executable, source and wrapper SHA in the evidence. This is an explicit benchmark setup, not a packaged runtime dependency.

```sh
times=$(python3 - <<'PY'
from fractions import Fraction
xs=[Fraction(1,4)+i*Fraction(37,20) for i in range(32)]
print(','.join(f'{x.numerator}/{x.denominator}' for x in xs))
PY
)
taskset -c 2-5 ./bin/rvl-preview --input /path/to/fixture.mp4 --times "$times" \
  --chroma center --parallel 4 --decode-mode cfr24 --outputs 1080 --output-dir rattle-1080
taskset -c 2-5 python3 ffmpeg-dense-reference.py --ffmpeg /path/to/ffmpeg \
  --input /path/to/fixture.mp4 --output ffmpeg-1080 --lane group41
cmp rattle-1080/out.1080 ffmpeg-1080/out.1080
python3 -c 'import json; assert json.load(open("rattle-1080/pts.json")) == json.load(open("ffmpeg-1080/pts.json"))'
```

The Rattle invocation should report `decode_route=cfr24`. Test all four comparator routes on the same fixture when reproducing the screen: `stream42`, `stream31`, `group22`, `group41`. For paired replication, fix the two fastest valid controls after three balanced screen rotations, warm up each lane once and run each of the six permutations twice on the same CPU affinity. Time file input to the committed output directory; verify the one output and PTS after each timed invocation. The harness in this directory expects an already-built comparator, a pinned source archive, and the [published exact SDO oracle rows](../../../evidence/alpha12/sdo-runs.jsonl); it does not alter the extracted release.

Bound harness positional arguments: extracted alpha.12 executable, matching FFmpeg executable, comparator Python path, normalized fixture, source oracle JSONL, new scratch output directory (pre-created), a colon-separated FFmpeg shared-library path (empty for static, if independently verified), and the FFmpeg upstream tarball path. Use the same four CPU affinity IDs and matching network-isolated process budget if available. The harness intentionally does not build FFmpeg. FFmpeg rebuilds with different toolchains or configure paths may produce a different executable hash; log and identify them as rebuilds rather than the exact binary.
