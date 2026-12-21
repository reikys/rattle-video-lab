#!/usr/bin/env bash
set -euo pipefail
d="$(cd "$(dirname "$0")";pwd -P)"
src="$(cd "$d/../../../src/sparse-preview";pwd -P)"
out="$(mktemp -d)"
trap 'rm -f -- "$out/test-session-cache" "$out/test-idr-anchor"; rmdir -- "$out"' EXIT
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$src" "$d/test-session-cache.c" "$src/session-cache.c" -o "$out/test-session-cache"
( cd "$out"; ./test-session-cache )

cc -std=c11 -O2 -Wall -Wextra -Werror -I"$src" "$d/test-idr-anchor.c" "$src/native-gop-times.c" "$src/native-gop-plan.c" "$src/batch-pts.c" -o "$out/test-idr-anchor"
( cd "$out"; ./test-idr-anchor )
