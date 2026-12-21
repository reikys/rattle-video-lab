#!/usr/bin/env bash
set -euo pipefail
[[ $# == 2 ]] || { echo 'usage: build-padded-left-1080-controls.sh CONFIGURED_FFMPEG_NEW_OUTPUT_DIR_BASE CONFIGURED_CONTROLS_DEST'; exit 2; }
f=$(realpath -e "$1"); out=$(realpath -m "$2")
r=$(cd "$(dirname "$0")/.." && pwd)
test ! -e "$out"; test -f "$f/ffbuild/config.mak"; grep -q '^HAVE_X86ASM=yes' "$f/ffbuild/config.mak"
mkdir "$out"
cc -std=c11 -O2 -fPIC -Wall -Wextra -Werror -c "$r/src/padded-raw/bridge-padded-half-mmap.c" -o "$out/bridge.o"
for kind in planar directy; do
 cc -std=c11 -O3 -march=x86-64-v3 -Wall -Wextra -Werror -I"$f" \
   -Wl,-rpath-link,"$f/libavutil" -Wl,-rpath-link,"$f/libswscale" -L"$f/libavutil" -L"$f/libswscale" \
   "$r/bench/padded/one-sws-$kind.c" "$out/bridge.o" -l:libswscale.so.10 -l:libavutil.so.61 -lm -o "$out/one-sws-$kind"
done
cc -std=c11 -O3 -march=x86-64-v3 -Wall -Wextra -Werror \
 "$r/bench/padded/one-c-reference.c" "$out/bridge.o" -o "$out/one-sws-purec"
(cd "$out"; sha256sum one-sws-*)
