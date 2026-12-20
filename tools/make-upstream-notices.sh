#!/usr/bin/env bash
# Reproduce conservative, verbatim source notices from the pinned Rattle tree.
set -euo pipefail
if [[ $# != 1 ]]; then echo 'Usage: make-upstream-notices.sh PINNED_RATTLE_ROOT' >&2; exit 2; fi
cd "$1"
files=(
  LICENSE NOTICE rattle/LICENSE rattle/NOTICE
  rattle/library/core/src/third_party/memchr/LICENSE-MIT
  rattle/library/core/src/third_party/memchr/UNLICENSE
  rattle/library/core/src/third_party/bisection/LICENSE-APACHE
  rattle/library/core/src/third_party/bisection/LICENSE-MIT
  rattle/library/core/src/third_party/unicode/LICENSE
)
for name in "${files[@]}"; do test -f "$name"; done
printf '%s\n\n' 'Upstream Rattle, anthropics/rattle commit 3237c1496bb7566637d2bacf51c67d8c984d4e56.' \
  'The package contains Rattle-generated executable code. FFmpeg and AnTT are not redistributed in this bundle.' \
  'The upstream license and notice texts reproduced below are unmodified.'
for name in "${files[@]}"; do printf '\n---------- %s ----------\n' "$name"; cat -- "$name"; printf '\n'; done
