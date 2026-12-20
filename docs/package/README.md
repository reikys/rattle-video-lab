# Rattle Video Lab v0.1.0-alpha.2

The Rattle engine converts tightly packed, 8-bit I420 frames to NV12 without
changing sample values. It does not invoke FFmpeg. Keep both executables in
`bin/`; no Git checkout, compiler, or FFmpeg installation is required.

**Requirements:** Linux x86-64, glibc 2.34 or later, mounted `/proc`, and a
writable destination filesystem that supports `O_TMPFILE` and linking the
anonymous output file. Tested on a Debian Linux host with AVX2. Native macOS,
native Windows, and musl/Alpine are not verified.

## Run the included sample

From the unpacked directory, run:

```sh
sha256sum -c SHA256SUMS
./bin/rattle-video-lab --version
./bin/run-bundled-example
sha256sum -c expected-output.sha256
```

The report has status `ok` and 3 frames. The verified result is 144 bytes at
`sample/result-nv12.yuv` and matches `sample/expected-nv12.yuv`. Use a new name
for a second output, since existing paths are never overwritten.

```sh
./bin/rattle-video-lab --input sample/fixture-i420.yuv --output sample/second-output.nv12 --width 8 --height 4 --json
```

Input must be headerless and unpadded I420 with even width and height between
2 and 1920×1080. Container decoding, encoding, and timestamps are not handled.
For a named file, a valid result is published only after conversion and the
length check succeed; streams are not atomic. Exit 4 means the name already
exists. Exit 7 means the JSON could not be delivered; verify the output before
retrying, as it may have been published. With `--output - --json`, raw video goes
to stdout and JSON goes to stderr.

The Rattle engine uses the official Stage0 compiler in `--unproved` mode, not
O3 or a formal proof. This release does not establish a Rattle speedup. The
[public repository](https://github.com/reikys/rattle-video-lab) has in-page
validation images, scoped performance controls and commands to reproduce them.

[한국어](README.ko.md) · [License](LICENSE) · [Third-party notices](THIRD-PARTY-NOTICES.txt) · [Build provenance](BUILD-PROVENANCE.txt)
