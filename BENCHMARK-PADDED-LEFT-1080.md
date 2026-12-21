# Padded 4K LEFT to one 1080p NV12 file

![warm input: FFmpeg 9.1 libswscale, 135.6 milliseconds, Independent C, 90.1 milliseconds, Rattle O3, 83.4 milliseconds.  cold input: FFmpeg 9.1 libswscale, 320.0 milliseconds, Independent C, 254.5 milliseconds, Rattle O3, 264.1 milliseconds.  Byte-identical outputs over 24 balanced blocks per cache case.](assets/alpha21-padded-left-1080.svg)

Measured using the Linux v0.1.0-alpha.21 executable on a fixed, independently selected recording: a 72-frame raw input at 3840×2160 (8-bit LEFT I420; Y/U/V strides 4096/2048/2048 bytes), written to one 1920×1080 NV12 file. All lanes used the same four logical CPUs on an AMD EPYC 7763 host. Each cache case has 24 balanced paired blocks and byte-identical 223,948,800-byte outputs. The native Rattle O3 path was built without a formal application proof.

## Warm input

| Implementation | Wall median / p95 (ms) | CPU median (ms) | FPS | Peak child RSS (MiB) | Baseline ÷ Rattle, paired median (95% CI) |
|:--|--:|--:|--:|--:|--:|
| FFmpeg 9.1 libswscale (`planar41`) | 135.6 / 293.1 | 383.6 | 531.1 | 236.2 | 1.613× (1.559–1.914) |
| Independent C (`purec41`) | 90.1 / 226.8 | 214.7 | 799.0 | 231.3 | 1.137× (1.074–1.299) |
| Rattle O3 | 83.4 / 204.8 | 207.3 | 863.8 | 231.3 | — |

`planar41` is the strongest exact FFmpeg-derived comparator by the lowest paired median ratio. The separate lowest FFmpeg median was `directy41` at 135.4 ms; the table keeps the conservative paired comparator.

## Cold input pages

| Implementation | Wall median / p95 (ms) | CPU median (ms) | FPS | Peak child RSS (MiB) | Baseline ÷ Rattle, paired median (95% CI) |
|:--|--:|--:|--:|--:|--:|
| FFmpeg 9.1 libswscale (`planar41`) | 320.0 / 515.6 | 595.7 | 225.0 | 236.2 | 1.222× (1.120–1.284) |
| Independent C (`purec41`) | 254.5 / 300.2 | 202.6 | 282.9 | 231.3 | 0.950× (0.899–1.022) |
| Rattle O3 | 264.1 / 346.6 | 197.8 | 272.6 | 231.3 | — |

`planar41` is the strongest exact FFmpeg-derived comparator by the lowest paired median ratio. It also had the lowest wall median among those FFmpeg routes.

Maximum resident input pages before any timed lane in the cold cohort: 0. This describes the input only.

The FFmpeg-derived route uses pinned optimized FFmpeg 9.1 libswscale; the optimized C comparator is independent of libswscale. In both recorded conditions the C/Rattle interval crosses 1×, so the medians alone do not establish a speed advantage between those paths. All ratios are paired per block, not quotients of the displayed medians. Intervals use 30,000 paired bootstrap resamples. p95 is descriptive. FPS is 72 ÷ wall median. RSS is the largest individual child peak, not aggregate memory.

The read-to-durable-output boundary excludes source decoding, encoding, muxing and input preparation. The cold condition refers to verified input-page eviction, not an empty cache everywhere or a cold disk guarantee. Do not infer a general cold-cache or p95 performance advantage, or a performance win against independent C.

Footage provenance: [NASA HyspIRI media catalog](https://science.nasa.gov/svs/hyspiri-resources/), PilotStepUp recording, 72 frames beginning at 12 s. This is a distinct recording from the same broader source collection as the development footage, not a cross-camera validation. No NASA media is redistributed or endorsement implied.


## Reproduce

[Exact inputs, benchmark controls, and rerun instructions](docs/REPRODUCE-PADDED-LEFT-1080.md). [Warm raw observations](evidence/padded-left-1080/warm/runs.jsonl) · [Cold raw observations](evidence/padded-left-1080/cold/runs.jsonl).

The early 11-lane study on this recording (same O3 worker, before help/version packaging) and the final packaged five-lane rerun were separate cohorts. The packaged rerun uses the fastest eligible 4-way direct FFmpeg variants and the tuned FFmpeg CLI, plus the independent C control. The package contains no NASA media. Independent C comparisons changed across cohorts; do not infer superiority over optimized C. A synthetic packaged 4K sample is separately verified for one output and for all five unchanged two-output modes. Peak child RSS is per process, not a process-tree memory total or file cache footprint.

The earlier 11-lane run on the same recording measured 1.564× [1.504, 1.688] warm and 1.107× [1.047, 1.202] cold against its strongest paired FFmpeg control. The cold reruns disagree on whether the advantage reaches 1.20×, so the speed claim is for warm input only. The validated archive is 415,089 bytes; the two tracked clean builds took 11.49 and 13.27 seconds in this environment and generated identical archives.
