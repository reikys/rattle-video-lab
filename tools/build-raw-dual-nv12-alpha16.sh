#!/usr/bin/env bash
# Build and test the alpha.16 archive without downloading or installing anything.
set -euo pipefail
if [[ $# != 3 ]]; then
  echo 'Usage: build-raw-dual-nv12-alpha16.sh VERIFIED_RATTLE PINNED_RATTLE_SOURCE_TAR_GZ NEW_OUTPUT_DIRECTORY' >&2
  exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
compiler=$(realpath -e "$1")
archive=$(realpath -e "$2")
dest=$(realpath -m "$3")
[[ $(uname -s)/$(uname -m) == Linux/x86_64 && -x "$compiler" && ! -e "$dest" && ! -L "$dest" ]]
export LC_ALL=C
umask 022
pin=3237c1496bb7566637d2bacf51c67d8c984d4e56
compiler_sha=f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0
archive_sha=4e5d430bc3da0ac290af65d97899923e08cb2941e95258d198666c8b752446f0
printf '%s  %s\n' "$compiler_sha" "$compiler" "$archive_sha" "$archive" | sha256sum --strict -c -
scratch=$(mktemp -d "$(dirname "$dest")/.rvl-nv12-build.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
name=rattle-video-lab-v0.1.0-alpha.16-linux-x86_64-raw-dual-nv12
src="$scratch/source"; stage="$scratch/$name"; upstream="$scratch/upstream"
mkdir -p "$scratch/home" "$scratch/final" "$src" "$stage/bin" "$upstream"
tar -xzf "$archive" --no-same-owner --no-same-permissions --strip-components=1 -C "$upstream"
cp "$root/src/experiments/raw-center-dual-nv12.rt" "$src/candidate.rt"
cp "$root/src/experiments/launcher-raw-dual-nv12.c" "$src/launcher-nv12.c"
cp "$root/src/native-os/lib.rt" "$src/os.rt"
core="$upstream/rattle/library/core/src/lib.rt"
env -i HOME="$scratch/home" LC_ALL=C PATH=/usr/bin:/bin "$compiler" build \
  --unproved -O3 --whole-program --threads 1 --library-crates core,os --crate-name app \
  --output "$stage/bin/rvl-pyramid-nv12-core" "core=$core" "os=$src/os.rt" "app=$src/candidate.rt,core,os"
cc -std=c11 -O2 -Wall -Wextra -Werror -Wconversion -DRVL_REQUIRE_V3 '-DRVL_PYRAMID_VERSION="v0.1.0-alpha.16"' \
  "$src/launcher-nv12.c" -o "$stage/bin/rattle-pyramid-nv12"
install -m644 "$root/LICENSE" "$root/NOTICE" "$root/RAW-DUAL-NV12.md" "$stage/"
bash "$root/tools/make-raw-upstream-notices.sh" "$upstream" > "$stage/THIRD-PARTY-NOTICES.txt"
printf 'Rattle official compiler %s\nPinned upstream %s\nNative O3; specialized, unproved. No FFmpeg runtime included.\n' "$compiler_sha" "$pin" > "$stage/BUILD-PROVENANCE.txt"
python3 "$root/tools/make-dual-nv12-demo.py" "$stage/sample"
(cd "$stage"; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$scratch/manifest"
install -m644 "$scratch/manifest" "$stage/SHA256SUMS"
(
  cd "$stage"
  sha256sum --strict -c SHA256SUMS
  test "$(./bin/rattle-pyramid-nv12 --version)" = 'Rattle Video Lab NV12 Pyramid v0.1.0-alpha.16'
  env -i PATH=/usr/bin:/bin LC_ALL=C ./bin/rattle-pyramid-nv12 --input sample/one-4k-center.i420 --output-dir "$scratch/preview" --chroma-center --json
  cd "$scratch/preview"; sha256sum --strict -c "$stage/sample/expected.sha256"
)
tar --format=gnu --sort=name --owner=0 --group=0 --numeric-owner --mtime=@0 -C "$scratch" -cf - "$name" |
  gzip -n > "$scratch/final/$name.tar.gz"
(cd "$scratch/final"; sha256sum "$name.tar.gz" > SHA256SUMS)
mv -T --no-clobber "$scratch/final" "$dest"
test ! -e "$scratch/final"
