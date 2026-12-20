#!/usr/bin/env bash
# Recreate a benchmark video only; no source media is shipped.
# Preserve explicit LEFT, or convert the documented colocalized VP9 default.
set -euo pipefail
if [[ $# != 3 ]];then echo 'usage: normalize-left-fixture.sh SOURCE.webm left|vp9-topleft-default NEW.mp4' >&2;exit 2;fi
src=$1;mode=$2;out=$3
case "$mode" in
 left) filters='fps=24,format=yuv420p';;
 vp9-topleft-default) filters='fps=24,zscale=chromalin=topleft:chromal=left:filter=bilinear:dither=none,format=yuv420p';;
 *) echo 'unsupported source mode' >&2;exit 2;;
esac
probe=$(ffprobe -v error -select_streams v:0 -show_entries 'stream=codec_name,width,height,pix_fmt,field_order,color_range,color_space,color_primaries,color_transfer,chroma_location:format=duration' -of json "$src")
printf '%s' "$probe" | python3 -c '
import json,sys
p=json.load(sys.stdin);s=p["streams"][0];i=sys.argv[1]
assert (s["codec_name"],s["width"],s["height"],s["pix_fmt"])==("vp9",3840,2160,"yuv420p")
assert s.get("color_range")=="tv"
for key in ("color_space","color_primaries","color_transfer"): assert s.get(key)=="bt709",(key,s.get(key))
if i=="left": assert s.get("chroma_location")=="left"
else: assert s.get("chroma_location","unspecified")=="unspecified"
assert float(p["format"]["duration"])>=20
' "$mode"
# The camera source profile must be independently established; this is not an
# automatic color converter for arbitrary mixed or untagged footage.
ffmpeg -nostdin -hide_banner -loglevel error -n -threads:v 3 -i "$src" -map 0:v:0 -an \
 -frames:v 480 -filter_threads 2 -vf "$filters" -pix_fmt yuv420p -c:v libx264 -threads:v 3 \
 -preset ultrafast -crf 19 -chroma_sample_location left \
 -x264-params 'cabac=1:chromaloc=0:open-gop=0:bframes=2:b-adapt=0:keyint=48:min-keyint=48:scenecut=0' \
 -video_track_timescale 12288 -movflags +faststart -f mp4 "$out"
sha256sum "$out"
