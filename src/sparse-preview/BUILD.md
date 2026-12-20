# Build provenance of the current private guarded preview candidate

This package is an x86-64 Linux candidate, not a released artifact. A clean
source-keyed release requires independent audit and exact package benchmark.

## Upstream and original build fingerprint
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

## Rebuild the launcher and genuine Rattle program
1. In a clean build tree, materialize both exact upstream sources and make
   the matching shared FFmpeg libraries from the corresponding archive
   BUILD.md. Use generated FFmpeg headers from that pin. Preserve library
   SONAME files in bundle/lib; the file name is not reformatted.
2. Build Rattle core artifacts from rattle/library/core/src/lib.rt with
   the official compiler: interface, codegen-interface and bodies;
   then object -O3. Build app bodies from hosted-center-pyramid.rt against
   these interfaces, then app object -O3 including the core bodies.
   Generate imports for both app and core objects. The recorded downstream
   source exactly uses guarded-bridge/avdecode_prefetch.c, avdecode.c and
   avdecode.h, not former experimental conditionals.
3. Compile the imports, avdecode_prefetch.c and included bridge with
   GCC -std=c11 -O2 -Wall -Wextra -Werror -DRVL_HOSTED_MOV_ONLY=1.
   Include generated and pinned source headers, dynamically link
   libavformat.so.63, libavcodec.so.63, libavutil.so.61, libm and pthread.
   Match the original RPATH of $ORIGIN/../lib using --disable-new-dtags.
   Use the resulting image in official rattle link --unproved
   --foreign-stack 2097152 --crate-name app along with app/core objects
   to create bundle/bin/rvl-preview-core. This is not a formal proof.
4. Compile rvl-preview-launcher-guarded.c using
   -std=c11 -O2 -Wall -Wextra -Werror into bundle/bin/rvl-preview.
   No external helper is invoked by the resulting packaged CLI.
5. Verify SHA256SUMS, exact ELF requirements, complete source/distribution
   notices and replacement-compatible local dynamic libs. Retest real
   commands in a clean extract, malformed/unsupported admission, output
   mutation and cancellation, and repeat the frozen native comparison
   on this same archive rather than transferring previous prototype numbers.

The proof-only alternate Libav source patch adds a fixed diagnostic marker.
It was locally loaded in a copied archive with the unchanged launcher and
core; exact bytes and timestamps matched. Do not include the alternate
binary or patch in the distributed default runtime.
