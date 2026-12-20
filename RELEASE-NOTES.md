# v0.1.0-alpha.2 · Safer file output for agents

This Linux x86-64 prerelease hardens file output and error handling. The CLI
still converts tightly packed 8-bit I420 to NV12, with no change to the input
formats or dimensions it supports. This release makes no speed claim and does
not add macOS or Windows support.

- **No partial file at the destination.** The launcher writes file output to an
  unnamed file on the destination filesystem and only links it to the requested
  name after successful conversion and a length check. In a simultaneous-writer
  test, exactly one writer won and its output matched the reference. An existing
  destination symlink was left untouched.
- **Check the exit code as well as JSON.** If a requested JSON report cannot be
  delivered, the CLI exits with code `7`. A completed file output can still
  exist: verify it before retrying. The failed-report test confirmed that the
  valid result was retained.
- **Parent cancellation.** In an isolated test, terminating the launcher while
  conversion was in flight sent `SIGTERM` to the worker and left neither a
  named partial output nor a named staging file.

The candidate passed byte-level Linux acceptance checks for file and raw stdout
output, including a 1920×1080 file case, and rejection checks for malformed
input and output conflicts. Atomic publication applies to file output only.
With `--output -`, discard any streamed bytes if the command fails.

**Requirements:** Linux x86-64, glibc 2.34 or later, mounted `/proc`, and a
writable destination filesystem that supports `O_TMPFILE` and permits linking
the unnamed file to its final name. Use a trusted working directory and keep
the input unchanged during conversion.

Run the bundled sample without Git, a Rattle compiler, or FFmpeg; keep the
launcher and Rattle core together in `bin/`. The benchmark highlights are
separate controls: **8.15×** was reported for a Mac C resize kernel, and
**1.88×** was measured when changing FFmpeg 9.1 decoder thread settings on one
H.264 clip. Neither establishes a Rattle speedup.
