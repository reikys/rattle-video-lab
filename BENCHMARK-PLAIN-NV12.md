# Reproduce the plain I420 → NV12 audit

This is a second benchmark of the existing published Linux x86-64-v3
v0.1.0-alpha.3 binary, separate from numeric gamma 0.8 + NV12. It measures
read-to-close wall time for plain packed raw conversion, with no codec,
resize, gamma, or range conversion. It is not an H.264 or MPEG result.

## Artifacts and data

- [Published alpha.3 Linux archive](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.3):
  SHA-256 `ff8f1f3ff39ed42ff6cc22c52d51b5adda8220e9849ae0a35a4bb15722d9330c`.
  The benchmark checked the archive and the launcher/native core extracted
  from it. Their SHA-256 values are in the [summary](evidence/plain-nv12-summary.json).
- The FFmpeg reference is 9.1, commit `74e4393595cf2b5857f0da925c4e0dd74ea306e5`,
  built with NASM and x86 SIMD enabled, with executable SHA-256
  `bdde9eddd1ab9306841f5234677356d9847389987c0c6c4b37518e5acbf81854`.
  Use a separate label when rebuilding FFmpeg to a different binary hash.
- [Source MP4: MDN Flower](https://raw.githubusercontent.com/mdn/shared-assets/main/videos/flower.mp4),
  SHA-256 `0cd83d944a6ca7822b4a8306cecc60a36e859b041f6702c6a1ad9ead78924451`.
  [Source MP4: Sintel trailer](https://media.w3.org/2010/05/sintel/trailer.mp4),
  SHA-256 `b670602fa00934ca27c4351bb0efe7ea7a07fae57284e44226025eeed7c51254`.
  No footage or prepared frames are included.

## Prepare outside the timed region

Use an optimized FFmpeg build with one decode/filter thread to take the first
120 source frames. Preserve Flower's raw code values. Normalize only Sintel
from the assumed limited range to full range **before timing**. Sintel's timed
input and output are both declared full range; neither lane transforms it.

```sh
"$FFMPEG" -hide_banner -nostdin -loglevel error -n -threads 1 -filter_threads 1 \
  -i flower.mp4 -map 0:v:0 -an -sn -dn -frames:v 120 \
  -c:v rawvideo -threads:v 1 -pix_fmt yuv420p -f rawvideo flower.i420
"$FFMPEG" -hide_banner -nostdin -loglevel error -n -threads 1 -filter_threads 1 \
  -i sintel.mp4 -map 0:v:0 -an -sn -dn -frames:v 120 \
  -vf 'scale=in_range=tv:out_range=pc,format=yuv420p' \
  -c:v rawvideo -threads:v 1 -f rawvideo sintel-fullrange.i420
sha256sum -c <<'SHA'
331598c6a903a6e69f983bfa2010d1f7b49271c41b5b9aa8312acc0ca37882d7  flower.i420
e4d32ade83fdc020c2a4628a386cd5d00344de06a59e61a4770f217d822c53b5  sintel-fullrange.i420
SHA
```

## Compare on one Linux logical CPU

Pin the controller and both programs to the same one available logical CPU
(the recorded run used index 4). Process 120 frames of 960×540 Flower or
854×480 Sintel. Example process commands for Flower, using fresh output names:

```sh
"$FFMPEG" -hide_banner -nostdin -loglevel error -n -filter_threads 1 -threads 1 \
  -f rawvideo -pixel_format yuv420p -video_size 960x540 -i flower.i420 \
  -pix_fmt nv12 -frames:v 120 -c:v rawvideo -threads:v 1 -f rawvideo ffmpeg-draft.nv12
"$RATTLE" --input flower.i420 --output rattle.nv12 --width 960 --height 540 --json
```

For Sintel substitute the corresponding input and dimensions; add
`-color_range pc` before `-i` and again before FFmpeg's output options.
For the pilot alternative replace `-pix_fmt nv12` with `-vf format=nv12`.
Warm each FFmpeg route once, then do five pilot runs per route in alternating
order, fixing the lower median route before paired timing. Both clips selected
`-pix_fmt nv12`. Warm both selected lanes, then run 24 alternating AB/BA pairs.

To match the measured boundary, time FFmpeg plus its controller's no-clobber
publication (link the draft into the fresh result name and unlink the draft
on the same filesystem) and JSON receipt written before timing ends.
Rattle's CLI performs its own publication and JSON report. Timer includes
process startup, read, write and close. No explicit fsync or cache flush.
Use an identical staging filesystem. Independently check afterward that
all Y bytes were unchanged and that U and V were interleaved in order. Check
byte length and digest of every output against the summary, and verify
120 frames from the Rattle report. The aggregate ratio is the median of
within-pair FFmpeg/Rattle wall times; the 95% interval uses 20,000 paired
bootstrap resamples (seed `0x2134`, nearest-rank bounds).

The compact [run CSV](evidence/plain-nv12-runs.csv) contains warm-ups,
route-pilot and paired measurements, not paths or original media. To audit
the recorded bytes and recompute the ratios/intervals and the SVG without
running a new timing trial, run `python3 tools/render-plain-nv12.py`.
