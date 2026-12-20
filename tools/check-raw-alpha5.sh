#!/usr/bin/env bash
# Launch the user examples against synthetic data in clean temporary output.
set -euo pipefail
if [[ $# != 1 ]]; then
  echo 'Usage: tools/check-raw-alpha5.sh BUILT_PACKAGE' >&2
  exit 2
fi
package=$(realpath -e "$1")
(cd "$package"; sha256sum --quiet -c SHA256SUMS)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
mkdir "$tmp/home"
cd "$tmp"
run() { env -i LANG=C PATH=/unavailable HOME="$tmp/home" "$@"; }
test "$(run "$package/bin/rattle-video-lab" --version)" = "Rattle Video Lab v0.1.0-alpha.5"
test "$(run "$package/bin/rattle-fanout" --version)" = "Rattle Video Lab Fan-Out v0.1.0-alpha.5"
run "$package/bin/rattle-video-lab" --input "$package/sample/sample-i420.yuv" \
  --output sample-output.nv12 --width 8 --height 4 --json
run "$package/bin/rattle-video-lab" --input "$package/sample/sample-i420.yuv" \
  --output gamma-output.nv12 --width 8 --height 4 \
  --luma-lut "$package/sample/gamma08.lut" --range-full --json
run "$package/bin/rattle-video-lab" --input "$package/sample/sample-4k-i420.yuv" \
  --output half.i420 --width 3840 --height 2160 --box2-center --json
run "$package/bin/rattle-fanout" --input "$package/sample/sample-4k-i420.yuv" \
  --output-dir fanout --chroma-center --json
sha256sum -c "$package/sample/expected-output.sha256"
cmp half.i420 fanout/half-1920x1080.i420

run "$package/bin/rattle-video-lab" --input "$package/sample/sample-left-4k.i420" \
  --output left-output.i420 --width 3840 --height 2160 --box2-left --json > left.json
python3 -c 'import json; out=json.load(open("left.json")); assert (out["status"],out["frames"],out["output"],out["chroma_location"])==("ok",1,"left-output.i420","left")'
sha256sum --strict -c "$package/sample/left-output.sha256"
if run "$package/bin/rattle-video-lab" --input "$package/sample/sample-left-4k.i420" \
  --output unexpected.i420 --width 3840 --height 2160 --box2-left --box2-center --json; then
  exit 2
fi
test ! -e unexpected.i420
