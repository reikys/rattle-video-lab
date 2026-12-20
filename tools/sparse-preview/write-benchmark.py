"""Generate the trusted-scope benchmark document from the packaged runs."""
import argparse,json
from pathlib import Path

def compose(a):
    p=Path(a.release_dir)
    fs=[("ISS Earth observations",p/"iss-earth-summary.json"),("Kīlauea lava lake",p/"kilauea-lake-summary.json")]
    d=[(name,json.loads(f.read_text())) for name,f in fs]
    assert all(v['file_output_verified'] and v['paired_blocks']==12 and
               all(c['screen_gate'] for c in v['comparisons'].values()) for _,v in d)
    text="""# Indexed H.264 preview: release benchmark

The packaged Linux CLI extracts **seven requested times** from 20-second 4K
H.264 MP4 inputs and writes 1080p and 540p raw I420 frames and exact rational
PTS. This tests a sparse preview job, not full decoding, encoding, audio,
general-purpose transcoding, or isolated Rattle-kernel speed.

![Paired wall-time speedup for the two native 4K test sources, with the strongest matched FFmpeg CLI baseline and 95% intervals](assets/indexed-sparse-preview.svg)

## Matched results

| Native 4K source | Command | Median wall (s) | p95 wall (s) | Median CPU (s) | Median peak child RSS (MiB) |
|:--|:--|--:|--:|--:|--:|
"""
    for name,r in d:
        for key,label in (('rattle','Rattle sparse preview'),('each4','FFmpeg 9.1 CLI · each4'),('each3','FFmpeg 9.1 CLI · each3')):
            z=r['lanes'][key]
            text+=f"| {name} | {label} | {z['wall_median_s']:.3f} | {z['wall_p95_s']:.3f} | {z['cpu_median_s']:.3f} | {z['max_child_rss_median_kib']/1024:.1f} |\n"
    text+='\n| Source | Reference | Median paired speedup | 95% paired bootstrap |\n|:--|:--|--:|--:|\n'
    for name,r in d:
        for key in ('each4','each3'):
            z=r['comparisons'][key]
            lo,hi=z['ci95']
            text+=f"| {name} | {key} | **{z['paired_speedup']:.2f}×** | {lo:.2f}–{hi:.2f} |\n"
    return text+"""
## Method

- Exact pinned FFmpeg 9.1 CLI, revision 74e4393595cf2b5857f0da925c4e0dd74ea306e5,
  with assembly, AVX2 and pthreads enabled. Both references use a separate
  accurate seek for each requested time, fixed graph thread count 1;
  each4 uses 4 decoder / 2 swscale threads, each3 uses 3 / 1.
  These choices were frozen from different development clips before processing
  the validation footage. Other exact reference strategies were considered
  during development, including sequential, grouped seek and multi-input.
- AMD EPYC 7763 Linux x86-64 AVX2 cloud, four logical CPUs for every lane.
  Twelve balanced three-way blocks per source with warmups and recorded raw
  observations. Wall time includes index work as applicable, decode, both
  output sizes, PTS output, staging, synchronization and final publication.
  Peak child RSS is a per-observed process-family maximum, not whole-system
  memory or a sum across processes. Uncertainty is bootstrap resampling of
  paired block ratios, not a quotient of the separate wall medians.
- Each included invocation returned all seven selected PTS exactly and
  both complete pixel streams matched the independent rational timestamp/scalar
  box oracles byte for byte. Source clips were natively 3840×2160 and then
  normalized once to 20 seconds of 24 fps, 8-bit CENTER I420 encoded in a
  controlled closed-GOP H.264 MP4. There was no upscaling. No audio and no
  quality trade-off between the three compared paths.
- Libav decodes the compressed input; Rattle is used for the pixel outputs.
  Same-bridge Libav/libswscale was close in the development-only control.
  This result is a measured workflow comparison against pinned FFmpeg CLI
  commands; it does not imply that the filter itself is faster by these
  ratios or that a custom Libav integration cannot match it.

## Reproduction

Source 1: [ISS crew Earth observations, 4K](https://svs.gsfc.nasa.gov/30771),
source excerpt 12–32 s, credit NASA Johnson. Source 2:
[Halemaʻumaʻu lava lake, 4K](https://www.usgs.gov/media/videos/kilauea-volcano-halemaumau-crater-summit-vent-lava-lake-4k),
excerpt 104–124 s, credit U.S. Geological Survey. We do not redistribute either
fixture here or suggest any endorsement.

Fixed requests: 21/100, 11/5, 541/100, 46/5, 59/5, 801/50 and 92/5 seconds.
The exact command selects the first presentation frame at or after a
requested time. The program rejects unsupported or ambiguous cases.

The [benchmark tools](tools/sparse-preview/) contain the threshold-crossing
FFmpeg reference, the same I/O worker, the matching oracle, and the paired
runner. Supply the exact package binary, pinned FFmpeg/ffprobe and
[evidence](evidence/sparse-preview/) to reproduce the calculations. The
shipped sample is a tiny synthetic self-check and was not timed here.
"""

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('release_dir');p.add_argument('output')
    a=p.parse_args()
    Path(a.output).write_text(compose(a))
