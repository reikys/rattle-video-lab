#!/usr/bin/env bash
# Rebuild a Linux package with an independently generated sample. No network/install.
set -euo pipefail
if [[ $# != 3 ]]; then
 echo 'Usage: build-gamma-alpha17.sh VERIFIED_RATTLE PINNED_RATTLE_SOURCE_TAR_GZ NEW_OUTPUT_DIRECTORY' >&2
 exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
tool=$(realpath -e "$1"); arc=$(realpath -e "$2"); dest=$(realpath -m "$3")
[[ $(uname -s)/$(uname -m) == Linux/x86_64 && -x "$tool" && ! -e "$dest" && ! -L "$dest" ]]
export LC_ALL=C
umask 022
compiler=f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0
upstream=4e5d430bc3da0ac290af65d97899923e08cb2941e95258d198666c8b752446f0
printf '%s  %s\n' "$compiler" "$tool" "$upstream" "$arc" | sha256sum --strict -c -
d=$(mktemp -d "$(dirname "$dest")/.rvl-gamma-build.XXXXXXXX")
trap 'rm -rf -- "$d"' EXIT
name=rattle-video-lab-v0.1.0-alpha.17-linux-x86_64-raw-dual-nv12-gamma
stage="$d/$name"; mkdir -p "$stage/bin" "$d/upstream" "$d/home" "$d/final" "$d/inputs"
tar -xzf "$arc" --no-same-owner --no-same-permissions --strip-components=1 -C "$d/upstream"
core="$d/upstream/rattle/library/core/src/lib.rt"
cp "$root/src/experiments/raw-center-dual-nv12.rt" "$d/inputs/candidate.rt"
cp "$root/src/gamma-raw/fused-gamma.rt" "$d/inputs/fused-gamma.rt"
for variant in candidate fused-gamma; do
  if [[ $variant == candidate ]]; then binary=rvl-pyramid-nv12-core; else binary=rvl-pyramid-nv12-gamma08-core; fi
  env -i HOME="$d/home" LC_ALL=C PATH=/usr/bin:/bin "$tool" build \
   --unproved -O3 --whole-program --threads 1 --library-crates core,os --crate-name app \
   --output "$stage/bin/$binary" "core=$core" "os=$root/src/native-os/lib.rt" "app=$d/inputs/$variant.rt,core,os"
done
cc -std=c11 -O2 -Wall -Wextra -Werror -Wconversion -DRVL_REQUIRE_V3 '-DRVL_PYRAMID_VERSION="v0.1.0-alpha.17"' \
 "$root/src/gamma-raw/launcher-gamma.c" -o "$stage/bin/rattle-pyramid-nv12"
install -m644 "$root"/{LICENSE,NOTICE,RAW-DUAL-NV12-GAMMA.md} "$stage/"
bash "$root/tools/make-raw-upstream-notices.sh" "$d/upstream" > "$stage/THIRD-PARTY-NOTICES.txt"
printf 'Rattle native O3, specialized/unproved. No FFmpeg runtime.\nRattle source 3237c1496bb7566637d2bacf51c67d8c984d4e56\nCompiler SHA-256 %s\n' "$compiler" > "$stage/BUILD-PROVENANCE.txt"
python3 "$root/tools/make-gamma-demo.py" "$stage/sample"
(cd "$stage"; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$d/manifest"
install -m644 "$d/manifest" "$stage/SHA256SUMS"
(
  cd "$stage"
  sha256sum --strict -c SHA256SUMS
  test "$(./bin/rattle-pyramid-nv12 --version)" = 'Rattle Video Lab NV12 Pyramid v0.1.0-alpha.17'
  env -i PATH=/usr/bin:/bin LC_ALL=C ./bin/rattle-pyramid-nv12 --input sample/one-4k-center.i420 --output-dir "$d/plain" --chroma-center --json
  (cd "$d/plain"; sha256sum --strict -c "$stage/sample/expected.sha256")
  env -i PATH=/usr/bin:/bin LC_ALL=C ./bin/rattle-pyramid-nv12 --input sample/one-4k-center.i420 --output-dir "$d/gamma" --chroma-center --luma-gamma-08 --json
  (cd "$d/gamma"; sha256sum --strict -c "$stage/sample/gamma08-expected.sha256")
)
tar --format=gnu --sort=name --owner=0 --group=0 --numeric-owner --mtime=@0 -C "$d" -cf - "$name" |
 gzip -n > "$d/final/$name.tar.gz"
(cd "$d/final"; sha256sum "$name.tar.gz" > SHA256SUMS)
mv -T --no-clobber "$d/final" "$dest"
test ! -e "$d/final"
