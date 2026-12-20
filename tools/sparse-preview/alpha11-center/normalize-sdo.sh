#!/usr/bin/env bash
set -euo pipefail
[[ $# == 3 && "$2" == exact-tags ]]
in=$1;out=$3
loc=$(python3 - "${in%.mp4}.json" <<'PY'
import json,sys
z=json.load(open(sys.argv[1])); x=z['streams'][0]
assert (x.get('width'),x.get('height'),x.get('pix_fmt'),x.get('color_range'))==(3840,2160,'yuv420p','tv'),x
assert x.get('field_order')=='progressive' and float(z['format']['duration'])>=28,x
assert all(x.get(k)=='bt709' for k in ('color_space','color_primaries','color_transfer')),x
assert x.get('chroma_location') in ('left','center'),x
print(x['chroma_location'])
PY
)
filters='fps=24,format=yuv420p'
if [[ "$loc" == left ]]; then filters='fps=24,zscale=chromalin=left:chromal=center:filter=bilinear:dither=none,format=yuv420p'; fi
ffmpeg -nostdin -hide_banner -loglevel error -n -ss 8 -threads:v 3 -i "$in" -map 0:v:0 -an \
 -frames:v 480 -filter_threads 2 -vf "$filters" -pix_fmt yuv420p -c:v libx264 -threads:v 3 \
 -preset ultrafast -crf 19 -chroma_sample_location center \
 -x264-params 'cabac=1:chromaloc=1:open-gop=0:bframes=2:b-adapt=0:keyint=48:min-keyint=48:scenecut=0' \
 -video_track_timescale 12288 -movflags +faststart -f mp4 "$out"
sha256sum "$out"
