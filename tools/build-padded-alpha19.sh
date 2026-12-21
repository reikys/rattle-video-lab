#!/usr/bin/env bash
# Rebuild the padded Linux package from checked-in and pinned upstream source. No network.
set -euo pipefail
if [[ $# != 3 ]]; then
 echo 'Usage: build-padded-alpha19.sh VERIFIED_RATTLE PINNED_RATTLE_SOURCE_TAR_GZ NEW_OUTPUT_DIRECTORY' >&2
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
d=$(mktemp -d "$(dirname "$dest")/.rvl-padded19-build.XXXXXXXX")
trap 'rm -rf -- "$d"' EXIT
old=rattle-video-lab-v0.1.0-alpha.18-linux-x86_64-padded-nv12
name=rattle-video-lab-v0.1.0-alpha.19-linux-x86_64-padded-nv12
stage="$d/$name"; w="$d/work"
mkdir -p "$d/upstream" "$d/home" "$d/final" "$w"
bash "$root/tools/build-padded-alpha18.sh" "$tool" "$arc" "$d/previous"
echo "416c034229c16b7a57550345e3c5c14306d0ea357b7d3f1efa36f474c256a7ef  $d/previous/$old.tar.gz"|sha256sum --strict -c -
tar -xzf "$d/previous/$old.tar.gz" -C "$d" --no-same-owner --no-same-permissions
mv -T "$d/$old" "$stage"
tar -xzf "$arc" --no-same-owner --no-same-permissions --strip-components=1 -C "$d/upstream"
core="$d/upstream/rattle/library/core/src/lib.rt"
r(){ env -i HOME="$d/home" LC_ALL=C PATH=/usr/bin:/bin "$tool" "$@"; }
r interface --crate-name core --library-crates core --threads 1 --output "$w/core.rti" --codegen-output "$w/core.rtc" "$core"
r bodies --crate-name core --library-crates core --threads 1 --output "$w/core.rtb" --export-output "$w/core.rtg" "$core"
r object --crate-name core --library-crates core --threads 1 --output "$w/core.rto" -O3 "$w/core.rtb"
r bodies --crate-name app --library-crates core --threads 1 --output "$w/app-io1m.rtb" \
 --interface "$w/core.rti" --codegen-interface "$w/core.rtc" "$root/src/padded-raw/fused-padded-plain.rt"
r object --crate-name app --library-crates core --threads 1 --output "$w/app-io1m.rto" -O3 "$w/app-io1m.rtb" "$w/core.rtb"
r imports --crate-name app --threads 1 --output "$w/imports-io1m.o" "$w/core.rto" "$w/app-io1m.rto"
cc -std=c11 -Wall -Wextra -Werror -O2 -fPIC -c "$root/src/padded-raw/bridge-padded-mmap.c" -o "$w/strided-partition.o"
cc -pie "$w/imports-io1m.o" "$w/strided-partition.o" -o "$w/strided-partition.image"
r link --unproved --foreign-stack 2097152 --crate-name app --output "$stage/bin/rvl-pyramid-nv12-padded-core" \
 --image "$w/strided-partition.image" "$w/app-io1m.rto" "$w/core.rto"
# Keep the original ELF source basename for byte-for-byte rebuilds.
install -m644 "$root/src/padded-raw/launcher-plain.c" "$w/launcher.c"
cc -std=c11 -Wall -Wextra -Werror -Wconversion -O2 -DRVL_REQUIRE_V3 '-DRVL_PYRAMID_VERSION="v0.1.0-alpha.19"' \
 "$w/launcher.c" -o "$stage/bin/rattle-pyramid-nv12"
install -m644 "$root/RAW-PADDED-PLAIN.md" "$stage/RAW-PADDED.md"
sed 's/(RAW-PADDED-PLAIN.md)/(RAW-PADDED.md)/' "$root/RAW-PADDED-PLAIN.ko.md" > "$stage/RAW-PADDED.ko.md"
cat > "$stage/BUILD-PROVENANCE.txt" <<'CONTENTS'
Native specialized Rattle O3, unproved. No FFmpeg runtime.
Rattle source 3237c1496bb7566637d2bacf51c67d8c984d4e56.
Compiler SHA-256 f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0.
Previous packed kernels unchanged from v0.1.0-alpha.17. Linux x86-64-v3 only.
CONTENTS
rm -- "$stage/SHA256SUMS"
(cd "$stage"; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$d/manifest"
install -m644 "$d/manifest" "$stage/SHA256SUMS"
(
 cd "$stage"
 sha256sum --strict -c SHA256SUMS
 test "$(./bin/rattle-pyramid-nv12 --version)" = 'Rattle Video Lab NV12 Pyramid v0.1.0-alpha.19'
 for mode in plain gamma padded-plain padded-gamma; do
   args=()
   input=sample/one-4k-center.i420
   expected=expected.sha256
   if [[ $mode == *gamma ]]; then args+=(--luma-gamma-08); expected=gamma08-expected.sha256; fi
   if [[ $mode == padded-* ]]; then args+=(--padded-i420); input=sample/one-4k-center-padded.i420; fi
   env -i PATH=/usr/bin:/bin LC_ALL=C ./bin/rattle-pyramid-nv12 --input "$input" --output-dir "$d/$mode" --chroma-center "${args[@]}" --json
   (cd "$d/$mode"; sha256sum --strict -c "$stage/sample/$expected")
 done
)
tar --format=gnu --sort=name --owner=0 --group=0 --numeric-owner --mtime=@0 -C "$d" -cf - "$name" |
 gzip -n > "$d/final/$name.tar.gz"
(cd "$d/final"; sha256sum "$name.tar.gz" > SHA256SUMS)
mv -T --no-clobber "$d/final" "$dest"
test ! -e "$d/final"
