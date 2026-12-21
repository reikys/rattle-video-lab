# Preview sessions (Linux x86-64 AVX2)

When several requests progressively select frames from the same local video, keep one foreground session open per video and send requests only as you receive their results. Each job publishes a separate out.1080 (raw 1920×1080 yuv420p) and pts.json (exact source timestamp in 1/12288 units). The session can reuse confirmed frames without reopening a previously committed result. The original one-shot rvl-preview and batch paths are unchanged.

Run this from the extracted Linux archive:

    mkdir -m 700 previews
    printf 'preview\t0/1,1/8,1/4,1/2\nrepeat\t0/1,1/8,1/4,1/2\n' |
      ./bin/rvl-preview session --input sample-left/clip.mp4 --output-root previews --chroma left

Expected NDJSON:

    {"ok":true,"status":"ready","max_jobs":8,"max_cached_frames":32}
    {"ok":true,"job":"preview","frames":4,"hits":0,"misses":4,"decode_route":"cfr24"}
    {"ok":true,"job":"repeat","frames":4,"hits":4,"misses":0,"decode_route":"cfr24"}

Optional archive oracle checks:

    (cd previews/preview && sha256sum -c ../../sample-left/expected-1080.sha256)
    (cd previews/repeat && sha256sum -c ../../sample-left/expected-1080.sha256)

For a negotiated pipeline, start the command with stdin/stdout pipes, wait for the ready message, send one TSV line and read its result before sending the next. Ready confirms I/O setup, not media certification. A successful reply reports job, frames, hits, misses, and decode_route cfr24. Stop after eight replies or earlier by closing stdin. The command reads one job ID and one tab per line; timestamps are increasing rationals, one newline terminated request within 1 KiB. The output directory is existing, owner-private, trusted local storage. No symlinks on either input path or output-root path. Support is limited to 4K progressive certified CFR24 MP4/H.264 with the appropriate 8-bit CENTER/LEFT sampling, on Linux x86-64 AVX2 with openat2, regular local storage, anonymous O_TMPFILE, atomic no-replace rename, and directory durability. Both input and installed runtime must remain unchanged for the session. No network or persistent shared cache. Maximum 32 distinct frames (about 95 MiB of temporary cache storage); complete results consume separate space. No fallback to a different decode path.

Reports go to ordinary pipes, regular local files, or terminal slaves, not PTY masters or sockets. The request input has a 30-second deadline; pipe report backpressure is bounded independently, not a promise about local disk I/O. Exit 2 means the current job didn't publish or no job started; already acknowledged jobs remain intact. Exit 3 and output_committed:true mean the current job was renamed successfully but reporting or final durability confirmation failed. Inspect job directory before retrying. Existing destination names are never overwritten.

This is not a general transcoder. See [the exact two-client benchmark](BENCHMARK-SESSION-ALPHA14.md) for the supported operation, scope and limits.
