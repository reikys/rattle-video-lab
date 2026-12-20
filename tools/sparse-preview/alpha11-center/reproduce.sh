#!/usr/bin/env bash
set -euo pipefail
[[ $# == 4 && "$1" == /* && "$2" == /* && "$3" == /* && "$4" == /* ]]
cd -- "$(dirname -- "$0")"
original=$1
ref=$2
pkg=$3
o=$4
mkdir "$o"
printf '%s  %s\n' 42979e41f608805bc44da3c4cb5e5a80e0562d1bce86aba21a36ddb6e29c15ea "$original" | sha256sum -c --strict
ln -s "$original" "$o/source.mp4"
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,pix_fmt,color_range,color_space,color_transfer,color_primaries,chroma_location,field_order:format=duration -of json "$original" > "$o/source.json"
taskset -c 2-5 bash normalize-sdo.sh "$o/source.mp4" exact-tags "$o/fixture.mp4"
printf '%s  %s\n' 7a7167664a32b71282edcb1a9bf577606e50f93b8b37c358017b0efe4da356bb "$o/fixture.mp4" | sha256sum -c --strict
readarray -t t < <(python3 - <<'PY'
from fractions import Fraction
for i in range(32):print(Fraction(3*i,5))
PY
)
taskset -c 2-5 python3 -B request-oracle-center.py --ffmpeg "$ref" --ffprobe "$(command -v ffprobe)" \
 --input "$o/fixture.mp4" --output "$o/oracle" "${t[@]}"
z='flags=area:threads=2:in_chroma_loc=center:out_chroma_loc=center'
taskset -c 2-5 "$ref" -v error -nostdin -n -threads:v 1 -f rawvideo -pixel_format yuv420p -video_size 3840x2160 \
 -framerate 24 -chroma_sample_location center -i "$o/oracle/selected-4k.i420" -filter_complex_threads 1 \
 -filter_complex "[0:v]scale=1920:1080:$z,split=2[l][p];[p]scale=960:540:$z[s]" \
 -map '[l]' -c:v rawvideo -threads:v 1 -pix_fmt yuv420p -f rawvideo "$o/oracle/out.1080" \
 -map '[s]' -c:v rawvideo -threads:v 1 -pix_fmt yuv420p -f rawvideo "$o/oracle/out.540"
taskset -c 2-5 python3 -B screen-final-ffmpeg-lanes.py "$o" "$ref" "$o/fixture.mp4"
python3 - "$o" "$ref" "$pkg" <<'PY'
import hashlib,json,sys
from pathlib import Path
o,ff,pkg=map(Path,sys.argv[1:])
q=o/'oracle';p=pkg/'bin'
def h(f):
 f=Path(f).resolve()
 with f.open('rb') as b:return dict(path=str(f),sha256=hashlib.file_digest(b,'sha256').hexdigest())
z={k:h(v) for k,v in dict(native=p/'rvl-preview',core=p/'rvl-preview-core',index=p/'rvl-preview-index',
 ffmpeg=ff,fixture=o/'fixture.mp4',comparator='ffmpeg-dense-reference.py',manifest=q/'manifest.json',
 oracle_pixels=q/'out.1080',oracle_low=q/'out.540').items()}
z['helper_sha']={f['path']:f['sha256'] for f in [h('ffmpeg-dense-select.py'),h('ffmpeg-dense-grouped.py')]}
s=json.loads((o/'comparator-screen-selection.json').read_text())
z.update(label='SDO 4K CENTER alpha.11 dual raw previews, 32 fixed timestamps',cpus=[2,3,4,5],ffmpeg_lanes=s['lanes'])
(o/'freeze.json').write_text(json.dumps(z,indent=2)+'\n')
PY
taskset -c 2-5 python3 -B run-center-verified.py --frozen "$o/freeze.json" --output "$o/bench"
