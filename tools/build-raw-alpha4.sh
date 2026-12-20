#!/usr/bin/env bash
# Build the standalone Linux raw-frame package; no download, install, or publish.
set -euo pipefail
if [[ $# != 3 ]]; then
  echo 'Usage: tools/build-raw-alpha4.sh VERIFIED_RATTLE PINNED_RATTLE_SOURCE_TAR_GZ NEW_OUTPUT_DIRECTORY' >&2
  exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
compiler=$(realpath -e "$1")
archive=$(realpath -e "$2")
dest=$(realpath -m "$3")
[[ $(uname -s)/$(uname -m) == Linux/x86_64 ]]
[[ -x "$compiler" && -f "$compiler" && -f "$archive" && ! -e "$dest" && ! -L "$dest" ]]
export LC_ALL=C
pin=3237c1496bb7566637d2bacf51c67d8c984d4e56
compiler_sha=f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0
archive_sha=4e5d430bc3da0ac290af65d97899923e08cb2941e95258d198666c8b752446f0
check_sha() {
  local actual
  actual=$(sha256sum < "$2")
  [[ ${actual%% *} == "$1" ]] || { printf 'SHA-256 mismatch: %s\n' "$2" >&2; return 1; }
}
check_sha "$compiler_sha" "$compiler"
check_sha "$archive_sha" "$archive"
scratch=$(mktemp -d "$(dirname "$dest")/.rvl-build.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
mkdir -p "$scratch"/{upstream,source,home,install/bin}
src="$scratch/source"; stage="$scratch/install"
tar -xzf "$archive" --no-same-owner --no-same-permissions --strip-components=1 -C "$scratch/upstream"
cp -- "$root/src/experiments/lut-or-nv12-box4k.rt" "$src/lut-or-nv12.rt"
cp -- "$root/src/experiments/dual_nv12_box4k.rt" "$src/dual.rt"
cp -- "$root/src/native-os/lib.rt" "$src/os.rt"
core="$scratch/upstream/rattle/library/core/src/lib.rt"
build_engine() {
  (
    cd "$stage/bin"
    ulimit -v 12582912
    ulimit -f 524288
    env -i HOME="$scratch/home" PATH=/usr/bin:/bin LC_ALL=C "$compiler" build \
      --unproved -O3 --whole-program --threads 1 --library-crates core,os --crate-name app \
      --output "$stage/bin/$2" "core=$core" "os=$src/os.rt" "app=$src/$1,core,os"
  )
}
build_engine lut-or-nv12.rt rvl-native-core
build_engine dual.rt rvl-dual-core
cc -std=c11 -O2 -Wall -Wextra -Werror -DRVL_REQUIRE_V3 '-DRVL_VERSION="v0.1.0-alpha.4"' \
  "$root/src/experiments/launcher-raw-box4k.c" -o "$stage/bin/rattle-video-lab"
cc -std=c11 -O2 -Wall -Wextra -Werror -DRVL_REQUIRE_V3 '-DRVL_FANOUT_VERSION="v0.1.0-alpha.4"' \
  "$root/src/experiments/dual_output_launcher.c" -o "$stage/bin/rattle-fanout"
install -m644 "$root/LICENSE" "$root/NOTICE" "$stage/"
bash "$root/tools/make-raw-upstream-notices.sh" "$scratch/upstream" > "$stage/THIRD-PARTY-NOTICES.txt"
python3 "$root/tools/make-raw-fixtures.py" "$stage/sample"
cat > "$stage/README.md" <<'README'
# Rattle Video Lab — Linux raw-frame package

Run on Linux x86-64-v3 (including AVX2), glibc 2.34 or newer, with
a mounted /proc and a trusted writable output filesystem. Keep the four
executables together. Git, the Rattle compiler and FFmpeg are not required
at runtime. Only packed 8-bit raw I420 input is supported; no compressed
media, audio, timestamps or native Mac/Windows. See BUILD-PROVENANCE.txt.

```sh
./bin/rattle-video-lab --input sample/sample-i420.yuv --output sample-output.nv12 --width 8 --height 4 --json
./bin/rattle-video-lab --input sample/sample-i420.yuv --output gamma-output.nv12 --width 8 --height 4 --luma-lut sample/gamma08.lut --range-full --json
./bin/rattle-video-lab --input sample/sample-4k-i420.yuv --output half.i420 --width 3840 --height 2160 --box2-center --json
./bin/rattle-fanout --input sample/sample-4k-i420.yuv --output-dir fanout --chroma-center --json
sha256sum -c sample/expected-output.sha256
cmp half.i420 fanout/half-1920x1080.i420
```

The raw file does not carry chroma metadata. Use --box2-center only
when the 3840×2160 input is packed CENTER I420; the output is packed
1920×1080 CENTER I420, not NV12.

The LUT is numerical full-range luma code-value mapping, not color
management. Single-file output uses O_TMPFILE and hard linking. Fan-Out
requires renameat2(RENAME_NOREPLACE) and a new output directory. Existing
destinations are not replaced. Binary stdout is not atomic.
README
{
  printf 'rattle_source=%s\nworkflow_run=50598345164\ncompiler_sha256=%s\n' "$pin" "$compiler_sha"
  printf 'rattle_source_archive_sha256=%s\n' "$archive_sha"
  printf 'engine_compiler=official upstream from-source bootstrap, optimized O3, unproved app\n'
  (cd "$src"; sha256sum dual.rt lut-or-nv12.rt os.rt)
} > "$stage/BUILD-PROVENANCE.txt"
(cd "$stage"; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$scratch/SHA256SUMS"
install -m644 "$scratch/SHA256SUMS" "$stage/"
bash "$root/tools/check-raw-alpha4.sh" "$stage"
mv -T --no-clobber "$stage" "$dest"
test ! -e "$stage"
