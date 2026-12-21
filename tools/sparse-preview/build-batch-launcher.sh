#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
p="$root/src/sparse-preview"
out=${1:-}
[[ -n "$out" && ! -e "$out" ]] || { echo 'Supply a new output launcher path.' >&2; exit 2; }
cc -std=c11 -O2 -Wall -Wextra -Werror -DRVL_REUSE_GROUPS -I"$p" \
 "$p/launcher.c" "$p"/native-gop-{env,exec,plan,results,supervisor,times,coalesce,index,command}.c \
 "$p"/batch-{cli,plan,pts,output}.c "$p"/session-{cli,cache}.c -o "$out"
