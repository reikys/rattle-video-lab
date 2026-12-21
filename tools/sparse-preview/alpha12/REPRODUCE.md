# Reproducing the CFR24 60-second comparisons

Use [the released alpha.12 archive](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.12) and verify its checksums. Use trusted immutable input in a writable, trusted workspace. CPU affinity was four logical CPUs (2–5) on AMD EPYC 7763. Use FFmpeg revision `74e4393595cf2b5857f0da925c4e0dd74ea306e5` built with hardware SIMD and pthreads for the comparator. FFmpeg 7.1.6 with libx264 and zscale was used separately for fixture normalization before timing.

- [NASA ISS 2160p source clip](https://assets.science.nasa.gov/content/dam/science/cds/svs/a030000/a030700/a030771/ISS_Crew_Earth_Observations_2160p.mp4), first 60 seconds (first 1440 samples after resampling). 
- [NASA SDO May 2024](https://svs.gsfc.nasa.gov/14593/), 2160p MP4, 8–68 seconds. Use the source/normalization procedure in the [60-second reproducibility tools](../alpha11-60s/REPRODUCE.md). Neither source nor derived video is bundled. No NASA endorsement is implied.

Start ISS normalization from its first frame. In the SDO recipe select 8–68 s before the same tested CENTER normalization. Decode with three decode threads and two filter threads and apply `fps=24,zscale=chromalin=left:chromal=center:filter=bilinear:dither=none,format=yuv420p`; take 1440 frames. Encode libx264 with three threads, ultrafast CRF 19, `cabac=1:chromaloc=1:open-gop=0:bframes=2:b-adapt=0:keyint=48:min-keyint=48:scenecut=0`, `-chroma_sample_location center -video_track_timescale 12288 -movflags +faststart`, with no audio. Verify CENTER, progressive 4K limited BT.709, initial PTS zero, row/frame counts and the fixture SHA in the identity record. Different normalized bytes are a different benchmark.

```sh
times=$(python3 - <<'PY'
from fractions import Fraction
print(','.join(f'{x.numerator}/{x.denominator}' for j in range(32) if (x:=Fraction(1,4)+j*Fraction(37,20))))
PY
)
taskset -c 2-5 ./bin/rvl-preview --input fixture.mp4 --times "$times" --chroma center \
  --parallel 4 --decode-mode cfr24 --output-dir rvl-output
```

The [reference comparator scripts](../alpha11-60s/) include the exact timestamp oracle, grouped 4×1 implementation, manifest handling and reference configuration. The published test checks both raw output SHA-256 values and the PTS array in each timed run. See the observed per-run results in `evidence/alpha12/`. A local replay with the instrumented harness must verify `decode_route=cfr24`; do not report speed for a fallback or relabel old alpha.11 results. Render the figure and CSV using `render-results.py ISS_SUMMARY.json SDO_SUMMARY.json OUTPUT_DIRECTORY`.

### Full three-lane timing

From this directory in a cloned repository, starting with the normalized fixture and the oracle directory produced by the preceding reference scripts, bind the public SHA identities to local paths and run the same 12-block harness (Python 3.11 or newer). Replace `iss` with `sdo` for the held-out solar footage:

```sh
python3 bind-replay.py ../../../evidence/alpha12/iss-identities.json \
  /path/to/extracted/alpha.12 /path/to/extracted/alpha.11 /path/to/pinned/ffmpeg \
  /path/to/fixture.mp4 /path/to/oracle freeze-iss.json
unshare -Urn -- taskset -c 2-5 python3 -B compare-cfr-opt-in.py \
  --frozen freeze-iss.json --output bench-iss
```

The binder verifies normalized fixture, oracle, executable and comparator hashes. A mismatched hash is a different build or data set; do not pass it off as this run. Bundle shared library checksums are verified separately before running. Keep generated local `freeze` and execution logs private unless paths are scrubbed.
