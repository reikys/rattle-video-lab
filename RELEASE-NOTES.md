# v0.1.0-alpha.1

First research alpha: an agent-friendly Linux x86-64 CLI for converting raw
I420 frames to NV12 using a Rattle engine. Includes a sample, exact output
hash, versioned executable archive, and licensing/provenance information.

Four deterministic three-frame inputs (2×2, 8×4, 66×34, and 1920×1080)
matched pinned FFmpeg 9.1 byte for byte. This is not a speed comparison.
The alpha uses official Stage0 with `--unproved`; no O3 or formal proof
is claimed. It does not decode containers or encode video. See the README
for glibc, trusted working directory and other limitations.
