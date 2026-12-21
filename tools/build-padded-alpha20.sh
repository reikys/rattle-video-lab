#!/usr/bin/env bash
# Rebuild the Linux package using the independently verified cached alpha.19 archive.
# The alpha.19 archive itself can be freshly rebuilt with build-padded-alpha19.sh.
set -euo pipefail
if [[ $# != 4 ]]; then
 echo 'Usage: build-padded-alpha20.sh VERIFIED_RATTLE PINNED_RATTLE_SOURCE_TAR_GZ VERIFIED_ALPHA19_TAR_GZ NEW_OUTPUT_DIRECTORY' >&2
 exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
tool=$(realpath -e "$1"); arc=$(realpath -e "$2")
prev=$(realpath -e "$3"); dest=$(realpath -m "$4")
[[ $(uname -s)/$(uname -m) == Linux/x86_64 && -x "$tool" && ! -e "$dest" && ! -L "$dest" ]]
export LC_ALL=C
umask 022
printf '%s  %s\n' \
 f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0 "$tool" \
 4e5d430bc3da0ac290af65d97899923e08cb2941e95258d198666c8b752446f0 "$arc" \
 1baca0f997a96bec918168d8dddcaf56be24af3a4f710bfde11b439f92f0d082 "$prev" |
 sha256sum --strict -c -
d=$(mktemp -d "$(dirname "$dest")/.rvl-padded20-build.XXXXXXXX")
trap 'rm -rf -- "$d"' EXIT
old=rattle-video-lab-v0.1.0-alpha.19-linux-x86_64-padded-nv12
name=rattle-video-lab-v0.1.0-alpha.20-linux-x86_64-padded-nv12
stage="$d/$name"; w="$d/work"
mkdir -p "$d/upstream" "$d/home" "$d/final" "$w"
tar -xzf "$prev" -C "$d" --no-same-owner --no-same-permissions
mv -T "$d/$old" "$stage"
(cd "$stage"; sha256sum --strict -c SHA256SUMS)
tar -xzf "$arc" --no-same-owner --no-same-permissions --strip-components=1 -C "$d/upstream"
core="$d/upstream/rattle/library/core/src/lib.rt"
r(){ env -i HOME="$d/home" LC_ALL=C PATH=/usr/bin:/bin "$tool" "$@"; }
r interface --crate-name core --library-crates core --threads 1 --output "$w/core.rti" --codegen-output "$w/core.rtc" "$core"
r bodies --crate-name core --library-crates core --threads 1 --output "$w/core.rtb" --export-output "$w/core.rtg" "$core"
r object --crate-name core --library-crates core --threads 1 --output "$w/core.rto" -O3 "$w/core.rtb"
r bodies --crate-name app --library-crates core --threads 1 --output "$w/app-io1m.rtb" \
 --interface "$w/core.rti" --codegen-interface "$w/core.rtc" "$root/src/padded-raw/fused-padded-left.rt"
r object --crate-name app --library-crates core --threads 1 --output "$w/app-io1m.rto" -O3 "$w/app-io1m.rtb" "$w/core.rtb"
r imports --crate-name app --threads 1 --output "$w/imports-io1m.o" "$w/core.rto" "$w/app-io1m.rto"
cc -std=c11 -Wall -Wextra -Werror -O2 -fPIC -c "$root/src/padded-raw/bridge-padded-mmap.c" -o "$w/strided-partition.o"
cc -pie "$w/imports-io1m.o" "$w/strided-partition.o" -o "$w/strided-partition.image"
r link --unproved --foreign-stack 2097152 --crate-name app --output "$stage/bin/rvl-pyramid-nv12-padded-left-core" \
 --image "$w/strided-partition.image" "$w/app-io1m.rto" "$w/core.rto"
install -m644 "$root/src/padded-raw/launcher-left.c" "$w/launcher.c"
cc -std=c11 -Wall -Wextra -Werror -Wconversion -O2 -DRVL_REQUIRE_V3 '-DRVL_PYRAMID_VERSION="v0.1.0-alpha.20"' \
 "$w/launcher.c" -o "$stage/bin/rattle-pyramid-nv12"
install -m644 "$root/RAW-PADDED-LEFT.md" "$root/RAW-PADDED-LEFT.ko.md" "$stage/"
python3 "$root/tools/generate-left-sample.py" "$stage/sample/one-4k-left-padded.i420"
install -m644 "$root/evidence/padded-alpha20/left-expected.sha256" "$stage/sample/left-expected.sha256"
cat > "$stage/BUILD-PROVENANCE.txt" <<'CONTENTS'
Native specialized Rattle O3, unproved. No FFmpeg runtime.
Rattle source 3237c1496bb7566637d2bacf51c67d8c984d4e56.
Compiler SHA-256 f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0.
Four CENTER workers unchanged from v0.1.0-alpha.19. Linux x86-64-v3 only.
CONTENTS
rm -- "$stage/SHA256SUMS"
(cd "$stage"; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$d/manifest"
install -m644 "$d/manifest" "$stage/SHA256SUMS"
(
 cd "$stage"
 sha256sum --strict -c SHA256SUMS
 test "$(./bin/rattle-pyramid-nv12 --version)" = 'Rattle Video Lab NV12 Pyramid v0.1.0-alpha.20'
 for mode in plain gamma padded-plain padded-gamma padded-left; do
   args=(--chroma-center)
   input=sample/one-4k-center.i420
   expected=expected.sha256
   if [[ $mode == *gamma ]]; then args+=(--luma-gamma-08); expected=gamma08-expected.sha256; fi
   if [[ $mode == padded-* ]]; then args+=(--padded-i420); input=sample/one-4k-center-padded.i420; fi
   if [[ $mode == padded-left ]]; then
      args=(--padded-i420 --chroma-left); input=sample/one-4k-left-padded.i420; expected=left-expected.sha256
   fi
   env -i PATH=/usr/bin:/bin LC_ALL=C ./bin/rattle-pyramid-nv12 --input "$input" --output-dir "$d/$mode" "${args[@]}" --json
   (cd "$d/$mode"; sha256sum --strict -c "$stage/sample/$expected")
 done
)
tar --format=gnu --sort=name --owner=0 --group=0 --numeric-owner --mtime=@0 -C "$d" -cf - "$name" |
 gzip -n > "$d/final/$name.tar.gz"
(cd "$d/final"; sha256sum "$name.tar.gz" > SHA256SUMS)
mv -T --no-clobber "$d/final" "$dest"
test ! -e "$d/final"
