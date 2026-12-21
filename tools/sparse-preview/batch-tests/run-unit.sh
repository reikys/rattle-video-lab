#!/usr/bin/env bash
set -euo pipefail
p=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$p/../../../src/sparse-preview" && pwd)
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
for t in plan pts output; do
  b=("$src/batch-plan.c")
  if [[ "$t" != plan ]]; then b+=("$src/batch-pts.c"); fi
  if [[ "$t" == output ]]; then b+=("$src/batch-output.c"); fi
  cc -std=c11 -O2 -Wall -Wextra -Werror -Wconversion -Wshadow -I"$src" "$p/test-batch-$t.c" "${b[@]}" -o "$d/test"
  "$d/test"
done
