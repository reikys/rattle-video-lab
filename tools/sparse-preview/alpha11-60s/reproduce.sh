#!/usr/bin/env bash
set -euo pipefail
[[ $# == 3 && "$1" == /* && "$2" == /* && "$3" == /* ]]
cd -- "$(dirname -- "$0")";me=$PWD
source_file=$1; ref=$2;pkg=$3
d="$me/work-60s";mkdir "$d"
printf '%s  %s\n' b06f353846d74cb812c2724fa133292dca460103a1c2e0a2155bc2186f9335d7 "$source_file" | sha256sum -c --strict
(cd "$pkg";sha256sum -c --strict SHA256SUMS)
ffprobe -v error -select_streams v:0 -show_entries 'stream=codec_name,width,height,pix_fmt,chroma_location,color_range,color_space,color_primaries,color_transfer,field_order:format=duration' -of json "$source_file" >"$d/source-probe.json"
python3 - "$d/source-probe.json" <<'PY'
import json,sys
q=json.load(open(sys.argv[1]));a=q['streams'][0]
assert (a.get('width'),a.get('height'),a.get('pix_fmt'),a.get('color_range'),a.get('chroma_location'),a.get('field_order'))==(3840,2160,'yuv420p','tv','left','progressive')
assert all(a.get(k)=='bt709' for k in ('color_space','color_primaries','color_transfer')) and float(q['format']['duration'])>=68
PY
taskset -c 2-5 ffmpeg -nostdin -n -hide_banner -loglevel error -ss 8 -threads:v 3 -i "$source_file" -map 0:v:0 -an \
 -frames:v 1440 -filter_threads 2 -vf 'fps=24,zscale=chromalin=left:chromal=center:filter=bilinear:dither=none,format=yuv420p' \
 -pix_fmt yuv420p -c:v libx264 -threads:v 3 -preset ultrafast -crf 19 -chroma_sample_location center \
 -x264-params 'cabac=1:chromaloc=1:open-gop=0:bframes=2:b-adapt=0:keyint=48:min-keyint=48:scenecut=0' \
 -video_track_timescale 12288 -movflags +faststart -f mp4 "$d/fixture.mp4"
printf '%s  %s\n' 001606c6dd937ffb0622d85bf7ba1598f9de22bcb728d4313735b3191625d43e "$d/fixture.mp4" | sha256sum -c --strict
readarray -t req < <(python3 - <<'PY'
from fractions import Fraction
for j in range(32): print(Fraction(1,4)+Fraction(37*j,20))
PY
)
taskset -c 2-5 python3 -B bench-code/request-oracle-center.py --ffmpeg "$ref" --ffprobe "$(command -v ffprobe)" --input "$d/fixture.mp4" --output "$d/oracle" "${req[@]}"
f='flags=area:threads=2:in_chroma_loc=center:out_chroma_loc=center'
taskset -c 2-5 "$ref" -v error -nostdin -n -threads:v 1 -f rawvideo -pixel_format yuv420p -video_size 3840x2160 \
 -framerate 24 -chroma_sample_location center -i "$d/oracle/selected-4k.i420" -filter_complex_threads 1 \
 -filter_complex "[0:v]scale=1920:1080:$f,split=2[l][p];[p]scale=960:540:$f[s]" \
 -map '[l]' -c:v rawvideo -threads:v 1 -pix_fmt yuv420p -f rawvideo "$d/oracle/out.1080" \
 -map '[s]' -c:v rawvideo -threads:v 1 -pix_fmt yuv420p -f rawvideo "$d/oracle/out.540"
python3 - "$d" <<'PY'
from pathlib import Path
import json,shutil,sys
d=Path(sys.argv[1]);a=d/'oracle';b=d/'late7/oracle';b.mkdir(parents=True)
m=json.loads((a/'manifest.json').read_text());assert len(m['selected'])==32
m['selected']=m['selected'][-7:];(b/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
for n,sz in [('out.1080',3110400),('out.540',777600)]:
 with (a/n).open('rb') as f,(b/n).open('xb') as g:
  f.seek(25*sz);shutil.copyfileobj(f,g,1024*1024);assert g.tell()==7*sz
PY
for tuple in "bench-code:$d" "bench-tail7:$d/late7";do
 code=${tuple%%:*}; x=${tuple#*:}
 (
 cd "$code"
 taskset -c 2-5 python3 -B screen-final-ffmpeg-lanes.py "$x" "$ref" "$d/fixture.mp4"
 python3 - "$x" "$ref" "$pkg" "$d/fixture.mp4" <<'PY'
import hashlib,json,sys
from pathlib import Path
x,ff,r,f=map(Path,sys.argv[1:]);p=r/'bin';o=x/'oracle'
def h(x):
 x=Path(x).resolve()
 with x.open('rb') as f:return dict(path=str(x),sha256=hashlib.file_digest(f,'sha256').hexdigest())
files=dict(native=p/'rvl-preview',core=p/'rvl-preview-core',index=p/'rvl-preview-index',
 ffmpeg=ff,fixture=f,comparator='ffmpeg-dense-reference.py',manifest=o/'manifest.json',
 oracle_pixels=o/'out.1080',oracle_low=o/'out.540')
z={k:h(v) for k,v in files.items()}
z['helper_sha']={q['path']:q['sha256'] for q in [h('ffmpeg-dense-select.py'),h('ffmpeg-dense-grouped.py')]}
s=json.loads((x/'comparator-screen-selection.json').read_text())
z.update(label='SDO May 2024 CENTER on the same alpha.11 package',cpus=[2,3,4,5],ffmpeg_lanes=s['lanes'])
(x/'freeze.json').write_text(json.dumps(z,indent=2)+'\n')
PY
 taskset -c 2-5 python3 -B run-center-verified.py --frozen "$x/freeze.json" --output "$x/bench"
 )
done
