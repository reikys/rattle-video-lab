#!/usr/bin/env bash
# Prepare the comparable pinned FFmpeg filter set without network/install.
set -euo pipefail
if [[ $# != 3 ]]; then
 echo 'Usage: build-reference-gamma-alpha17.sh PINNED_FFMPEG_SOURCE_TAR_GZ NASM NEW_DIRECTORY' >&2
 exit 2
fi
arc=$(realpath -e "$1"); nasm=$(realpath -e "$2"); target=$(realpath -m "$3")
printf '%s  %s\n' 4ae3618b0d38a14bb8f86a6b90de63c4b6b55d4de8e812a4900d07d2188b54de "$arc" | sha256sum --strict -c -
test -x "$nasm"
mkdir -- "$target"; cd "$target"
tar -xzf "$arc" --no-same-permissions --no-same-owner --strip-components=1
./configure --x86asmexe="$nasm" --enable-shared --disable-static --disable-autodetect \
 --disable-doc --disable-network --disable-everything --disable-ffplay --disable-ffprobe \
 --enable-ffmpeg --enable-swscale --enable-decoder=rawvideo,wrapped_avframe \
 --enable-encoder=rawvideo,wrapped_avframe --enable-demuxer=rawvideo \
 --enable-muxer=rawvideo,null --enable-filter=scale,format,lutyuv,lut,null,split \
 --enable-protocol=file,pipe
grep -E 'HAVE_X86ASM=yes|CONFIG_LUTYUV_FILTER=yes' ffbuild/config.mak
make -j4 ffmpeg
