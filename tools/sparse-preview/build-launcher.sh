#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
if [[ $# != 6 ]]; then
  echo 'usage: build-launcher.sh PINNED_RATTLE PINNED_RATTLE_LIBRARY PINNED_FFMPEG_SOURCE GENERATED_FFMPEG_HEADERS LIBAV_DIR WANTED_NEW_OUTPUT_DIR' >&2
  exit 2
fi
compiler=$(realpath -e "$1")
rattle=$(realpath -e "$2")
source=$(realpath -e "$3")
obj=$(realpath -e "$4")
lib=$(realpath -e "$5")
dest=$(realpath -m "$6")
printf 'f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0  %s\n' "$compiler" | sha256sum -c --strict
for f in libavformat.so.63 libavcodec.so.63 libavutil.so.61 libswresample.so.7; do
 test -f "$lib/$f"
done
for t in HAVE_AVX2 HAVE_X86ASM HAVE_PTHREADS; do grep -Fx "#define $t 1" "$obj/config.h"; done
for t in CONFIG_GPL CONFIG_NONFREE; do grep -Fx "#define $t 0" "$obj/config.h"; done
mkdir -- "$dest"
m=$(mktemp -d)
trap 'rm -rf -- "$m"' EXIT
mkdir -p "$dest/bin" "$dest/lib"
cp -- "$lib"/libavformat.so.63 "$lib"/libavcodec.so.63 "$lib"/libavutil.so.61 "$lib"/libswresample.so.7 "$dest/lib/"
base="$root/src/sparse-preview"
cd "$m"
"$compiler" interface --library-crates core --crate-name core --output core.interface "$rattle/core/src/lib.rt"
"$compiler" codegen-interface --library-crates core --crate-name core --output core.codegen-interface "$rattle/core/src/lib.rt"
"$compiler" bodies --library-crates core --crate-name core --output core.bodies "$rattle/core/src/lib.rt"
"$compiler" object -O3 --library-crates core --crate-name core --output core.object core.bodies
"$compiler" bodies --library-crates core --crate-name app --output preview.bodies --interface core.interface --codegen-interface core.codegen-interface "$base/kernel.rt"
"$compiler" object -O3 --library-crates core --crate-name app --output preview.object preview.bodies core.bodies
"$compiler" imports --crate-name app --output preview-imports.o preview.object core.object
cc -std=c11 -O2 -Wall -Wextra -Werror -DRVL_HOSTED_MOV_ONLY=1 -I"$obj" -I"$source" \
  preview-imports.o "$base/bridge/avdecode_prefetch.c" -L"$dest/lib" \
  -Wl,--disable-new-dtags,-rpath,'$ORIGIN/../lib' -Wl,-rpath-link,"$dest/lib" \
  -l:libavformat.so.63 -l:libavcodec.so.63 -l:libavutil.so.61 -lm -pthread -o image
"$compiler" link --unproved --foreign-stack 2097152 --crate-name app --output "$dest/bin/rvl-preview-core" --image image preview.object core.object
# Retain the same compiler input basename as the documented build.
cp -- "$base/launcher.c" rvl-preview-launcher-guarded.c
cc -std=c11 -O2 -Wall -Wextra -Werror rvl-preview-launcher-guarded.c -o "$dest/bin/rvl-preview"
(cd "$dest"; sha256sum bin/* lib/* > SHA256SUMS)
