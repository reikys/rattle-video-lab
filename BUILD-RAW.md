# Rebuild the Linux raw-frame alpha

This guide builds only the **v0.1.0-alpha.5 raw-frame** command-line package.
It does not include video decoding, audio, container timing, a web service,
or an automatic release. FFmpeg, Git, and the Rattle compiler are not needed
to run the completed package. Build and test on Linux x86-64-v3 (AVX2) with
glibc 2.34 or newer and /proc mounted. The build also needs Bash, a C compiler,
Python 3, GNU coreutils, and GNU tar. GCC 14.2.0 was used for the reference
launchers; other C toolchains may produce different executable hashes even
if their outputs match.

## Toolchain inputs

1. Obtain a locally verified Linux x86-64 Rattle compiler bootstrapped from
   [Rattle commit 3237c149](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56).
   Its uncompressed executable SHA-256 must be
   `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
   The reviewed [project bootstrap workflow run 50598345164](https://github.com/reikys/rattle-video-lab/actions/runs/50598345164)
   is one optional source if the artifact is still available. This project
   runner bootstrapped the upstream source; it is not an upstream binary release.
   Verify the successful run and artifact digest from GitHub, check the pinned
   source and matching bootstrap stages 4 and 5 in the run provenance, then
   decompress its `rattle.zst` and verify the executable SHA-256 above before
   allowing execution. If the artifact is unavailable, build the pinned
   toolchain using the upstream bootstrap instructions; this exact-replay
   script intentionally rejects a different executable digest.
2. Obtain the corresponding pinned
   [Rattle source archive](https://codeload.github.com/anthropics/rattle/tar.gz/3237c1496bb7566637d2bacf51c67d8c984d4e56).
   The archive SHA-256 must be
   `4e5d430bc3da0ac290af65d97899923e08cb2941e95258d198666c8b752446f0`.
   Its `core` library is used at build time. The scripts do not download,
   trust credentials, or use a separately installed Rattle library.

## Build and verify

From the repository root, use a new destination under an existing writable
parent. Allow temporary disk space for the unpacked toolchain source and
synthetic raw frames. Neither the compiler nor the source archive is copied
to the completed package.

```sh
bash tools/build-raw-alpha5.sh ./rattle ./rattle-source.tar.gz ./dist-alpha5
bash tools/check-raw-alpha5.sh ./dist-alpha5
```

The build generates samples from formulas, runs the actual CLI commands with
an empty tool search path, and verifies four output checksums plus CENTER standalone/fan-out parity and LEFT example hash and metadata. The package
includes the generated input samples, project and upstream notices, provenance,
and file checksums. To generate the same synthetic fixtures alone:

```sh
python3 tools/make-raw-fixtures.py ./sample-generated
```

For the engine compiler, this replay uses O3, whole-program compilation and
one compiler thread. The app was built with `--unproved`; that flag is not a
proof of application accuracy. The fixture hashes check results in this scope,
not performance. See the packaged README for examples and filesystem
requirements. The package does not produce or modify a Git tag or release.

For earlier releases, check out the corresponding verified release tag and follow its own build instructions.
