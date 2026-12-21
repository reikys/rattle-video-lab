# Keyframe-adjacent strict CFR24 seeks: alpha.15 vs alpha.14

For a progressive certified CFR24 MP4, a request just before an independently verified IDR picture can select that exact picture. Alpha.14 sometimes began replaying from the preceding GOP despite producing the same output. Alpha.15 advances the planning bound **only if** the rounded exact 1/12288 PTS is an audited IDR. The strict scanner's complete-media certificate, actual post-seek anchor validation, exact PTS checks, no-overwrite publication, and error behavior remain in force. Non-IDR lower ticks are unchanged. The legacy standalone and standard-fallback routes are unchanged.

![Keyframe-adjacent preview speedups vs alpha.14, 12 paired blocks per real clip](assets/idr-boundary-alpha15.svg)

| Fixture and case | alpha.14 median wall (s) | alpha.15 median wall (s) | Paired alpha.15 speedup (95% CI) |
|:--|--:|--:|--:|
| London Timelapse · IDR-adjacent | 5.05 | **0.43** | **11.92× [11.11, 12.95]** |
| Foster City Lagoon · IDR-adjacent | 3.71 | **0.85** | **4.52× [3.98, 5.01]** |
| London Timelapse · ordinary control | 2.73 | 2.85 | 0.97× [0.88, 1.03] |
| Foster City Lagoon · ordinary control | 2.91 | 2.75 | 1.07× [0.87, 1.22] |

This is an inter-version comparison for **three exact keyframe-adjacent 1080p previews** on four shared logical CPUs (Linux affinity 2–5). The same request rationals (1/96 s before the selected IDRs), binary inputs, exact source pixels, original PTS, and durability were used for both releases. There were 12 balanced pairs per boundary case and 10 per ordinary control. Intervals are percentile bootstraps of within-block ratios (20,000 resamples). The ordinary controls' intervals include parity; these tests do not establish equivalence or speed superiority there. Fresh per-run sessions, no cache hits. Strict batch and legacy one-shot outputs were also validated for both boundary and ordinary cases. Real clips and derivative construction are documented in [the fixture recipe](SESSION-BENCH-RECIPE.md). No real film is distributed in the release.

- Exact alpha.15 named launcher SHA-256: be9476a1215ebca2dc964b3674edb805c99fe4dc9aa57bac55b129c04f694d7f.
- Unchanged alpha.14 Rattle O3 core, scanner, and FFmpeg 9.1 shared libraries; no new codec behavior or general decoding/transcoding claim.
- [Raw slots and timing](evidence/idr-boundary-alpha15.jsonl) · [Frozen protocol and aggregate](evidence/idr-boundary-alpha15.json).
- To reproduce the IDR-adjacent requests, use the first three nonzero IDRs from the certified fixture index. For each IDR PTS p in 1/12288 units, request exactly p/12288 − 1/96 seconds as a rational. Confirm the selected PTS and compare exact I420 bytes against an independent dense FFmpeg oracle. The measured times are session start through the durable result and process return; oracle verification is excluded.

Linux x86-64 AVX2. The version-to-version results above are **not FFmpeg speed comparisons**.

## Separate control against optimized FFmpeg 9.1

We also gave FFmpeg the already rounded IDR timestamp and optimized direct seeks. This intentionally avoids charging FFmpeg the previous-version bug. We screened four configurations under the same CPU affinity and output/hash/PTS requirements; the fastest setting was three independently seeking one-thread tasks with exact PTS and final durability. It and the next fastest control were compared in 12 balanced matched blocks per clip. Exact H.264 IDR outputs on both routes, no cache hits.

| Clip | FFmpeg median (s) | alpha.15 median (s) | Paired alpha.15 speedup (95% CI) |
|:--|--:|--:|--:|
| London Timelapse | 0.515 | **0.432** | **1.25× [1.12, 1.32]** |
| Foster City Lagoon | 0.957 | 0.837 | 1.16× [0.94, 1.34] |

The Foster interval includes parity; the boundary correction is **not** evidence of general FFmpeg superiority. [FFmpeg matched ranges](evidence/idr-ffmpeg-alpha15.json) · [raw measured records](evidence/idr-ffmpeg-alpha15.jsonl). The previous alpha.14 concurrent preview study remains separately documented as a benchmark of that earlier named executable.
