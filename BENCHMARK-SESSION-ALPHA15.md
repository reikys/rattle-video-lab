# Concurrent preview sessions on the named alpha.15 build

**1.38× the speed of tuned, equally cached FFmpeg 9.1** (paired 95% interval **1.30–1.47×**). Two concurrent 4K H.264 sources, four shared logical CPUs (Linux process affinity 2–5), 1080p I420, exact source PTS and frame bytes. Alpha.15 total median was **11.69 s**, versus **16.55 s** for the conservative FFmpeg lane. Paired CPU savings were **50.9%**. This is not a general transcoding comparison.

![Scoped concurrent alpha.15 speedup versus equal-cache FFmpeg and alpha.13](assets/alpha15-session-vs-ffmpeg.svg)

| Lane | Total median (s) | Total p95 (s) | CPU median (s) | Paired alpha.15 speedup |
|:--|--:|--:|--:|--:|
| Rattle alpha.15 native session | **11.69** | **14.46** | **28.87** | Reference |
| FFmpeg 9.1 · stream42 · same reuse | 16.55 | 18.29 | 59.22 | **1.38× [1.30, 1.47]** |
| FFmpeg 9.1 · stream31 · same reuse | 16.33 | 20.04 | 55.70 | 1.44× [1.35, 1.48] |
| Published Rattle alpha.13 · no session reuse | 15.17 | 16.60 | 49.49 | 1.26× [1.19, 1.38] |

The slower paired improvement over the two separately prescreened FFmpeg lanes is used as the headline; ratios are within-block paired medians, not quotients of the listed independent medians. Entire session from common barrier to last durable job, using new application caches per run. CPU includes reaped workers, not peak RSS. First-response latency is a different metric: alpha.15 London's p95 was 2.21 s, slower than the direct no-cache alpha.13 control's 1.06 s and FFmpeg stream31's 2.07 s on this run; against the conservative FFmpeg stream42 it was 2.21 vs 2.87 s. Aggregate p95 and both clips’ total p95 were lower than both FFmpeg controls.

The two immutable real clips are London Timelapse and Foster City Lagoon. Four serial requests are revealed per concurrent client as prior outputs publish; independently restarted empty session caches, the same 17 requested outputs/12 distinct points per client. Same finite bounded reuse applied to FFmpeg and alpha.15, exact same durations and final I/O durability. Two prescreened strongest tuned FFmpeg 9.1 configurations (direct seeks and equivalent frame reuse) were rerun against the exact named candidate; 4 warmup two-client sessions plus 12 balanced four-lane blocks, **416 exact independent file/PTS validations**. The launcher SHA-256 was be9476a1215ebca2dc964b3674edb805c99fe4dc9aa57bac55b129c04f694d7f. The input recipe, synthetic archive quick start, and separate near-keyframe result are linked below.

[Dataset and procedure](SESSION-BENCH-RECIPE.md) · [Request protocol and samples](SESSION-PREVIEW.md) · [Aggregate and frozen facts](evidence/preview-session-alpha15.json) · [Timing records](evidence/preview-session-alpha15.jsonl) · [Separate keyframe correction outcome](BENCHMARK-IDR-ALPHA15.md)
