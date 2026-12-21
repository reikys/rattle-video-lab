# Linux indexed preview build

The release candidate targets Linux x86-64 AVX2 and glibc >=2.35. Parallel
mode needs /proc and close_range support. Use FFmpeg 9.1 revision
74e4393595cf2b5857f0da925c4e0dd74ea306e5 (configured generated headers and
matching packaged shared libraries) and native Rattle compiler revision
3237c1496bb7566637d2bacf51c67d8c984d4e56. Do not mix library versions.
The independent Rattle resize path uses O3 unproved specialization.

## Pinned upstream fingerprints

- FFmpeg 9.1 source revision 74e4393595cf2b5857f0da925c4e0dd74ea306e5;
  pinned upstream source archive SHA256
  4ae3618b0d38a14bb8f86a6b90de63c4b6b55d4de8e812a4900d07d2188b54de.
  Corresponding source includes full pristine archive, LGPL notice and
  exact configuration/build directions. Shared libraries are from this
  build; no downstream patch, no GPL or nonfree options. Cross-check all
  four actual packaged SHA256s, and match symbols/version requirements.
- Anthropic Rattle source revision 3237c1496bb7566637d2bacf51c67d8c984d4e56,
  official upstream source archive SHA256
  4e5d430bc3da0ac290af65d97899923e08cb2941e95258d198666c8b752446f0.
  Trusted official compiler SHA256 f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0.
  Do not substitute Stage0 or a community compiler. Follow upstream's
  official bootstrap process separately; the compiler is not part of the
  binary release. Original Rattle LICENSE/NOTICE included.
- Debian GCC 14.2.0-19, NASM 2.16.03, GNU binutils, pinned corresponding
  FFmpeg shared configure. Build host Linux x86-64. Dynamic ELF requirements
  measured glibc up to 2.35 across the bundle; existing execution
  proof is the recorded Linux environment only. Core requires AVX2.


## Rebuild the Rattle core and launcher

Generate the matching Rattle core interfaces and object from the pinned
upstream core library. Compile our kernel bodies with those interfaces,
`rattle object -O3`, and `rattle imports` using the resulting kernel and pinned
core object. The worker holds the native Rattle resize kernel and a small
FFmpeg MOV/H.264 integration using pinned file-descriptor IO. The launcher
and scanner are C, not Python wrappers. FFmpeg's CLI is only a separate
benchmark reference.

From `src/sparse-preview`, build the compiled parent:

    bash ../../tools/sparse-preview/build-batch-launcher.sh ./rvl-preview

The standalone launcher includes the batch CLI; place it beside the pinned
Rattle worker and scanner as above. Neither the standalone launcher nor the
worker needs Python at runtime. Run the C unit tests with

    bash ../../tools/sparse-preview/batch-tests/run-unit.sh

Use the exact generated/pinned FFmpeg source headers. Link the imported
objects, `bridge/avdecode_prefetch.c` (which includes `bridge/avdecode.c`)
and `bridge/native-positioned-write.c` before official
`rattle link --unproved --foreign-stack 2097152 --crate-name app`.
Use matching `libavformat.so.63`, `libavcodec.so.63`, `libavutil.so.61`,
`libm` and pthread. Build the helper from `index.c`. Both have the runtime
search path `$ORIGIN/../lib`. The worker also links
`bridge/native-positioned-write.c`. Name the scanner `rvl-preview-index` and
the Rattle worker `rvl-preview-core`. The helper links the controlled local
MOV/MP4 scan and never launches FFmpeg's CLI. Lay out `bin/` next to `lib/`
inside the extracted verified package.

Use trusted installed binaries and libraries and trusted immutable local
progressive files. The output directory must be new under a trusted writable
parent that supports directory fsync and no-replace rename. Default dual and
strict CENTER/LEFT scopes are unchanged; `--parallel 4` and `--outputs 1080`
are explicit choices. Check `--help`, bundled samples and `SHA256SUMS` for
the exact archived Linux build. Synthetic sample data do not support speed
claims. See the matching third-party notices and FFmpeg LGPL source archive.

The guarded scanner emits the optional static AVC marker after a complete,
bounded compatible scan. The launcher retains the previous per-IDR worker
path without that marker or when no more than four groups are present.
The Rattle worker's global output PTS remain strict across decoder resets.
Do not interpret the marker as formal verification of arbitrary inputs.

The index translation unit in `index.c` includes the pinned, separate scanner
bridge snapshot at `index-bridge/avdecode.c`, not the worker decode bridge.
With `FFBUILD`, `FFSOURCE` and `RUNTIME_LIBS` pointing to the pinned generated
FFmpeg objects, FFmpeg source and shared library directory, respectively:

    cc -std=c11 -O2 -Wall -Wextra -Werror -DRVL_HOSTED_MOV_ONLY=1 \
      -I"$FFBUILD" -I"$FFSOURCE" index.c cfr-audit.c sps-progressive.c -L"$RUNTIME_LIBS" \
      -Wl,--disable-new-dtags,-rpath,'$ORIGIN/../lib' -Wl,-rpath-link,"$RUNTIME_LIBS" \
      -l:libavformat.so.63 -l:libavcodec.so.63 -l:libavutil.so.61 -lm -pthread -o rvl-preview-index

For byte-identical parent layout when using the same compiler, replace the
`native-gop-*.c` glob above with the files in this order: env, exec, plan,
results, supervisor, times, coalesce, index, command.

## Opt-in CFR24 decode

Use `--decode-mode cfr24 --parallel 4` with otherwise supported, immutable MP4 inputs.
The positive eligibility check currently requires progressive Main-profile avc1,
a static associated SPS/PPS, one slice per picture, and an audited, contiguous 24 fps
packet timestamp track with a 1/12288 time base. Eligibility is not a universal
H.264 equivalence proof. Other supported files keep standard decoding; unsupported
files still fail rather than being converted or reinterpreted silently.

Only opt-in success records add `decode_route`: `cfr24`, `standard_ineligible`,
or `standard_retried`. Do not attribute a speedup to an ineligible or retried job.
Retries use separate attempt files and the original deadline. Standard output(s),
PTS checking, and no-clobber semantics are unchanged. No CFR behavior is enabled
by the default or by explicit `--decode-mode standard`.

## Foreground preview sessions

The alpha.14 launcher adds the opt-in stdin-driven bounded session. Build with the same command above and run the additional fixed-slot cache tests:

    bash ../../tools/sparse-preview/session-tests/run-unit.sh

This does not rebuild or change the native Rattle core or the indexed scanner. See the repository's SESSION-PREVIEW.md for inputs, Linux requirements, result files, and retry semantics. In addition to the existing kernel prerequisites, sessions require Linux openat2 (no symlinks), anonymous O_TMPFILE on the private destination filesystem, and a stable trusted installation, including companion executables and libraries. The Windows and macOS paths are not verified.
