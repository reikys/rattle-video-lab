#!/usr/bin/env bash
set -euo pipefail
d="$(cd "$(dirname "$0")";pwd -P)"
src="$(cd "$d/../../../src/sparse-preview";pwd -P)"
out="$(mktemp -d)"
trap 'rm -f -- "$out/test-session-cache"; rmdir -- "$out"' EXIT
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$src" "$d/test-session-cache.c" "$src/session-cache.c" -o "$out/test-session-cache"
( cd "$out"; ./test-session-cache )
