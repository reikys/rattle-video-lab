#!/usr/bin/env bash
# Generate the small synthetic 4K acceptance sample, not a performance input.
set -euo pipefail
if [[ $# != 4 ]]; then
  echo 'usage: make-smoke-sample.sh FFMPEG_WITH_LIBX264 PINNED_AUDIT_FFMPEG PINNED_AUDIT_FFPROBE NEW_OUTPUT_DIR' >&2; exit 2
fi
tools=$(cd "$(dirname "$0")" && pwd)
enc=$(realpath -e "$1"); dec=$(realpath -e "$2"); probe=$(realpath -e "$3")
out=$(realpath -m "$4")
mkdir -- "$out"
d=$(mktemp -d); trap 'rm -rf -- "$d"' EXIT
"$enc" -hide_banner -loglevel error -nostdin -n -f lavfi   -i 'testsrc2=duration=0.667:size=3840x2160:rate=24' -map 0:v:0 -an   -frames:v 16 -vf 'scale=3840:2160:out_chroma_loc=center,format=yuv420p'   -c:v libx264 -threads:v 2 -preset ultrafast -crf 25 -chroma_sample_location center   -x264-params 'cabac=1:chromaloc=1:open-gop=0:bframes=2:b-adapt=0:keyint=8:min-keyint=8:scenecut=0'   -video_track_timescale 12288 -movflags +faststart "$out/clip.mp4"
python3 -B "$tools/request-oracle.py" --ffmpeg "$dec" --ffprobe "$probe"   --input "$out/clip.mp4" --output "$d/expected" 0/1 1/8 1/4 1/2
cc -std=c11 -O2 -Wall -Wextra -Werror "$tools/box-oracle.c" -o "$d/box-oracle"
"$d/box-oracle" "$d/expected/selected-4k.i420" "$d/out.1080" "$d/out.540"
python3 - "$d" <<'PY'
import json,sys
from pathlib import Path
d=Path(sys.argv[1]);m=json.loads((d/'expected/manifest.json').read_text())
obj=dict(time_base=m['time_base'],pts=[s['pts'] for s in m['selected']])
(d/'pts.json').write_text(json.dumps(obj,separators=(',',':'))+'\n')
PY
(cd "$d"; sha256sum out.1080 out.540 pts.json) > "$out/expected.sha256"
(cd "$out"; sha256sum clip.mp4) > "$out/clip.sha256"
cat > "$out/README.md" <<'MD'
# Synthetic preview sample
This small CENTER H.264 MP4 is generated from FFmpeg's test pattern, not a historical
or benchmarking input. The encoder is for fixture generation and is not shipped.
From the extracted archive:
    ./bin/rvl-preview --input sample/clip.mp4 --times 0/1,1/8,1/4,1/2 --output-dir smoke
    (cd smoke && sha256sum -c ../sample/expected.sha256)
The reference bytes and PTS were independently calculated with a pinned decoder,
integer scalar-box oracle and rational-time selector.
MD
