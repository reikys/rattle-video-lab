#!/usr/bin/env bash
# Build the equally partitioned direct libswscale references from configured FFmpeg 9.1 source.
set -euo pipefail
if [[ $# != 2 ]]; then
 echo 'Usage: build-padded-alpha20-controls.sh FFMPEG_BUILD_ROOT NEW_OUTPUT_DIR' >&2;exit 2
fi
f=$(realpath -e "$1"); d=$(realpath -m "$2")
root=$(cd "$(dirname "$0")/.." && pwd)
test ! -e "$d"
test -f "$f/libavutil/libavutil.so.61"
test -f "$f/libswscale/libswscale.so.10"
mkdir "$d"
for k in pread mmap; do
  adapter="$root/bench/padded/bridge-strided-partition.c"
  if [[ $k == mmap ]]; then adapter="$root/bench/padded/bridge-strided-mmap.c"; fi
  cc -std=c11 -O2 -fPIC -Wall -Wextra -Werror -c "$adapter" -o "$d/adapter-$k.o"
  cc -std=c11 -O3 -march=x86-64-v3 -Wall -Wextra -Werror -I"$f" \
      -Wl,-rpath-link,"$f/libavutil" -Wl,-rpath-link,"$f/libswscale" \
      -L"$f/libavutil" -L"$f/libswscale" \
      "$root/bench/padded/strided-sws-left.c" "$d/adapter-$k.o" \
      -l:libswscale.so.10 -l:libavutil.so.61 -lm -o "$d/direct-left-$k"
  rm -- "$d/adapter-$k.o"
done
(cd "$d"; mv direct-left-mmap direct-left; sha256sum direct-left-pread direct-left)
