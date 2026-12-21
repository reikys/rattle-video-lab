#!/usr/bin/env bash
# Build the alpha.21 overlay from pinned release inputs. No network or checkout mutation.
set -euo pipefail
[[ $# == 5 ]] || { printf '%s\n' 'usage: build-half-overlay.sh OFFICIAL_RATTLE PINNED_SOURCE_TGZ VERIFIED_ALPHA20_TGZ v0.1.0-alpha.N NEW_DEST'; exit 2; }
r=$(realpath -e "$1"); a=$(realpath -e "$2"); old=$(realpath -e "$3"); v="$4"; dest=$(realpath -m "$5")
d=$(cd "$(dirname "$0")/.." && pwd)
[[ "$(uname -s)/$(uname -m)" = Linux/x86_64 && "$v" =~ ^v0\.1\.0-alpha\.[0-9]+$ && ! -e "$dest" && ! -L "$dest" ]]
export LC_ALL=C
umask 022
printf '%s  %s\n' f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0 "$r" 4e5d430bc3da0ac290af65d97899923e08cb2941e95258d198666c8b752446f0 "$a" 9b08c972580aeda4c16493f346a66d242c8654b59ff8567d5571c6bb69c80690 "$old" | sha256sum --strict -c -
w=$(mktemp -d "$(dirname "$dest")/.rvl-half-clean.XXXXXXXX")
trap 'rm -rf -- "$w"' EXIT
mkdir "$w"/{home,upstream,build,final}
name="rattle-video-lab-$v-linux-x86_64-padded-nv12"
stage="$w/$name"; build="$w/build"
mkdir "$stage"
tar -xzf "$old" --no-same-owner --no-same-permissions --strip-components=1 -C "$stage"
(cd "$stage"; sha256sum --strict -c SHA256SUMS)
tar -xzf "$a" --no-same-owner --no-same-permissions --strip-components=1 -C "$w/upstream"
core="$w/upstream/rattle/library/core/src/lib.rt"
install -m644 "$d/src/padded-raw/launcher-left.c" "$build/half-launcher.c"
install -m644 "$d/src/padded-raw/bridge-padded-half-mmap.c" "$build/half-bridge.c"
install -m644 "$d/src/padded-raw/fused-padded-left-half.rt" "$build/half-left.rt"
rt(){ env -i HOME="$w/home" LC_ALL=C PATH=/usr/bin:/bin "$r" "$@"; }
rt interface --crate-name core --library-crates core --threads 1 --output "$build/core.rti" --codegen-output "$build/core.rtc" "$core"
rt bodies --crate-name core --library-crates core --threads 1 --output "$build/core.rtb" --export-output "$build/core.rtg" "$core"
rt object --crate-name core --library-crates core --threads 1 --output "$build/core.rto" -O3 "$build/core.rtb"
rt bodies --crate-name app --library-crates core --threads 1 --output "$build/app.rtb" --interface "$build/core.rti" --codegen-interface "$build/core.rtc" "$build/half-left.rt"
rt object --crate-name app --library-crates core --threads 1 --output "$build/app.rto" -O3 "$build/app.rtb" "$build/core.rtb"
rt imports --crate-name app --threads 1 --output "$build/imports.o" "$build/core.rto" "$build/app.rto"
cc -std=c11 -Wall -Wextra -Werror -O2 -fPIC -c "$build/half-bridge.c" -o "$build/bridge.o"
cc -pie "$build/imports.o" "$build/bridge.o" -o "$build/half.image"
rt link --unproved --foreign-stack 2097152 --crate-name app --output "$stage/bin/rvl-pyramid-nv12-padded-left-half-core" --image "$build/half.image" "$build/app.rto" "$build/core.rto"
cc -std=c11 -Wall -Wextra -Werror -Wconversion -O2 -DRVL_REQUIRE_V3 "-DRVL_PYRAMID_VERSION=\"$v\"" "$build/half-launcher.c" -o "$stage/bin/rattle-pyramid-nv12"
install -m644 "$d"/RAW-PADDED-LEFT-1080{,.ko}.md "$stage/"
grep '  half-1920x1080.nv12$' "$stage/sample/left-expected.sha256" >"$stage/sample/left-1080-expected.sha256"
test "$(wc -l <"$stage/sample/left-1080-expected.sha256")" -eq 1
printf '%s\n' 'New padded LEFT half-only worker: official Rattle commit 3237c1496bb7566637d2bacf51c67d8c984d4e56 native O3, unproved.' 'Prior two-level worker binaries carried forward from independently verified alpha.20 unchanged.' >>"$stage/BUILD-PROVENANCE.txt"
rm -- "$stage/SHA256SUMS"
(cd "$stage"; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$w/manifest"
install -m644 "$w/manifest" "$stage/SHA256SUMS"
(cd "$stage"
 sha256sum --strict -c SHA256SUMS
 test "$(./bin/rattle-pyramid-nv12 --version)" = "Rattle Video Lab NV12 Pyramid $v"
 env -i PATH=/usr/bin:/bin LC_ALL=C ./bin/rattle-pyramid-nv12 --input sample/one-4k-left-padded.i420 --output-dir "$w/half-out" --chroma-left --padded-i420 --half-only --json > "$w/final/sample-run.json"
 python3 - "$w/final/sample-run.json" "$w/half-out" <<'PY'
import json,sys
from pathlib import Path
j=json.load(open(sys.argv[1])); d=Path(sys.argv[2])
assert j['frames']==1 and j['quarter'] is None and j['status']=='ok' and j['chroma_location']=='left'
assert sorted(x.name for x in d.iterdir())==['half-1920x1080.nv12']
PY
 (cd "$w/half-out"; sha256sum --strict -c "$stage/sample/left-1080-expected.sha256")
)
tar --format=gnu --sort=name --owner=0 --group=0 --numeric-owner --mtime=@0 -C "$w" -cf - "$name"|gzip -n >"$w/final/$name.tar.gz"
(cd "$w/final"; sha256sum "$name.tar.gz" >SHA256SUMS)
mv -T --no-clobber "$w/final" "$dest"
test ! -e "$w/final"
