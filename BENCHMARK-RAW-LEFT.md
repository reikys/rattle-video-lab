# Raw LEFT 4K → 1080p benchmark

This candidate implements the calibrated rounding of pinned FFmpeg 9.1
x86 AVX2 SWS_AREA for **packed limited-range BT.709 LEFT I420 only**.
It takes 3840×2160 8-bit input and writes one 1920×1080 LEFT I420 output.
It does not establish byte parity on other architectures, FFmpeg builds,
dimensions or pixel/chroma profiles. Built with the official Rattle
toolchain at O3, without an application proof.

```sh
./bin/rattle-video-lab --box2-left --width 3840 --height 2160 \
  --input 4k-left-bt709-limited.i420 --output 1080p-left.i420 --json
```

## Measured wall-time scope

Each case processes 24 frames, from warm prepared raw file read to new
output close. No range transfer, tone mapping, decode or encode occurs
inside the measurement. On one AMD EPYC 7763 host both lanes use the
same affinity: Linux CPU index 2 for the one-CPU budget, or indices
2,3,4,5 for the four-CPU budget. Affinity is not a claim of four active
Rattle filter threads. FFmpeg SIMD is enabled. The reference is FFmpeg 9.1
commit `74e4393595cf2b5857f0da925c4e0dd74ea306e5`, binary SHA-256
`bdde9eddd1ab9306841f5234677356d9847389987c0c6c4b37518e5acbf81854`.

The FFmpeg route is
`scale=1920:1080:flags=area:in_chroma_loc=left:out_chroma_loc=left`:
F0 uses the default filter-thread setting and F1/F2/F4 append the
corresponding `:threads=N`. Both lanes use new output paths, and
FFmpeg uses one rawvideo output thread. Pick the lowest median out of three
balanced exact pilot runs per FFmpeg route before timing the 24 pairs.
One-CPU pilots compare F0/F1, four-CPU pilots F0/F1/F2/F4.

Each pair compares file-to-file elapsed time with the same input and CPU
budget, with twelve trials in each execution order. Every output was
74,649,600 bytes and matched the independent reference digest outside the
timer. Median speedup is the median of per-pair FFmpeg wall time / Rattle
wall time. Intervals are from 10,000 paired resamples stratified by
starting lane. No durability or explicit storage flush is measured.

[Recorded CSV](evidence/raw-left/runs.csv) · [Statistics and output digests](evidence/raw-left/summary.json)
· [Original paired summaries](evidence/raw-left/source-summaries.json). Run
`python3 tools/render-raw-left.py` to regenerate the SVG and re-check
routes, paired orders, digest fields, medians and intervals without timing.

The [development and independent fixture rows](RAW-LEFT-MEASURED.md) preserve separate
CPU budgets. These data describe the raw LEFT stage only; they are not
evidence for a compressed H.264/MP4 or a general FFmpeg replacement.

## Clean alpha.5 package replay

The rebuilt Linux package was measured separately on the same fixed
independent input. All 24 exact pairs at each CPU budget produced the
same bytes and frames. Its Rattle engine was byte-identical to the earlier
candidate core. The versioned launcher SHA-256 is
`8b360c19619f278f8f8370aa1d1c05786c59476e12bbd2da034e7c77694f7f23`.

| Logical-CPU budget | FFmpeg median / p95 | Rattle median / p95 | Paired median ratio (95% interval) |
| --- | ---: | ---: | ---: |
| 1 | 268.9 / 460.8 ms | 130.7 / 408.6 ms | **2.17×** (1.62–2.69) |
| 4 | 161.9 / 306.7 ms | 115.5 / 297.4 ms | **1.34×** (1.10–1.57) |

![Earlier candidate study, separate from the package replay](assets/raw-left-box.svg)

The candidate study above is kept separately. The repetitions differ in observed
wall time; none is an end-to-end codec result. Both budgets kept the
same raw profile, hardware and output verification. See
[1-CPU raw measurements](evidence/raw-left/packaged-cove-1cpu.jsonl),
[4-CPU raw measurements](evidence/raw-left/packaged-cove-4cpu.jsonl)
and [CPU/RSS/dispersion statistics](evidence/raw-left/packaged-cove-summary.jsonl).

## Independent footage and credit

[La Jolla Cove 1 2023-12-11](https://commons.wikimedia.org/wiki/File:La_Jolla_Cove_1_2023-12-11.webm)
by **Fastily**, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
The [original WebM](https://upload.wikimedia.org/wikipedia/commons/e/ef/La_Jolla_Cove_1_2023-12-11.webm)
is 363,713,437 bytes, Commons SHA-1
`cbe4fbe7fc8fd0da7b2837a7e460ac02758c97c8`. Display-order frames 60–83
were fixed before timing. The original uses 10-bit BT.2020 HLG limited
LEFT; prepare 8-bit limited BT.709 SDR LEFT at the original dimensions
using linearization, primaries conversion and Mobius tone mapping
with FFmpeg/libzimg outside the timed region. The recorded preparation (FFmpeg 7.1.6 with libzimg) used this filter, with no
scale or frame-rate change:

```text
select=between(n\,60\,83),zscale=chromalin=left:rangein=limited:matrixin=2020_ncl:primariesin=2020:transferin=arib-std-b67:transfer=linear:npl=100,format=gbrpf32le,zscale=primaries=709,tonemap=tonemap=mobius:desat=0,zscale=filter=bilinear:transfer=709:matrix=709:range=limited:chromal=left,format=yuv420p
```

The prepared 298,598,400-byte input SHA-256 is
`f20f47b0ec6443d1863e55fc817245ff70730cf2a15e355d378b21f8536b2067`.
Both timed LEFT lanes produced output SHA-256
`0793fcd7a53d7449a26ee8ebd59e424405a3ab7218ae80b8277e8422eae16efd`.
The developmental and packaged analyses use exactly this input. No source footage, stills or derivatives from La Jolla Cove are distributed; the README example uses the bundled deterministic synthetic sample. Distribute any adapted footage
separately with attribution, preparation changes and CC BY-SA 4.0 terms.


For the measured replay, use the pinned executable, the normalized
`cove.i420` above, and an available logical CPU (repeat `--cpu` for the
four-CPU budget). Compare results only under matched budgets.

```sh
python3 tools/bench-raw-left-4k.py --input cove.i420 \
  --ffmpeg /path/to/pinned/ffmpeg --launcher /path/to/bin/rattle-video-lab \
  --work-dir /path/to/existing/writable-dir --cpu 2 \
  --sha256 0793fcd7a53d7449a26ee8ebd59e424405a3ab7218ae80b8277e8422eae16efd
```
