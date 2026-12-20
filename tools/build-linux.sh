#!/usr/bin/env bash
# Build the CLI from published source using the pinned official Stage0 toolchain.
set -euo pipefail
if [[ $# != 3 ]]; then
 echo 'Usage: tools/build-linux.sh PINNED_RATTLE_TREE ANTT_EXECUTABLE EMPTY_BUILD_DIR' >&2
 exit 2
fi
upstream=$(realpath -e "$1"); export ANTT=$(realpath -e "$2")
output=$(realpath -m "$3")
root=$(cd "$(dirname "$0")/.." && pwd)
stage0="$upstream/rattle/reference/stage0/stage0.sh"
sum=$(sha256sum "$stage0" | cut -d' ' -f1)
test "$sum" = 8dc10e71c3414fc09e990b6f8d30c7ad57c9c18fa9c396a7c2404abe4af4d352 ||
 { echo 'The pinned Rattle source tree is required.' >&2; exit 3; }
if test -e "$output"; then echo 'Choose a new build directory.' >&2; exit 4; fi
mkdir -p "$output"/{bin,work,cache,app,os}
install -m644 "$root/src/nv12_stream_core.rt" "$output/app/main.rt"
install -m644 "$root/src/native-os/lib.rt" "$output/os/lib.rt"
export WORK="$output/work" ANTT_CACHE_DIR="$output/cache"
export JOBS="${JOBS:-1}"
printf 'core %s\nos %s\napp %s core os\n' \
 "$upstream/rattle/library/core/src/lib.rt" "$output/os/lib.rt" "$output/app/main.rt" > "$WORK/crates"
"$stage0" --unproved "$WORK/crates" "$output/bin/rvl-native-core"
cc -std=c11 -O2 -Wall -Wextra -Werror '-DRVL_VERSION="v0.1.0-alpha.2"' "$root/tools/launcher.c" -o "$output/bin/rattle-video-lab"
python3 "$root/tools/check-native-frame-protocol.py" "$output/bin/rvl-native-core"
python3 "$root/tools/check-agent-cli.py" "$output/bin/rattle-video-lab" "$root/tools/launcher-command-manifest.json"
python3 "$root/tools/check-hardened-output.py" "$output/bin/rattle-video-lab"
