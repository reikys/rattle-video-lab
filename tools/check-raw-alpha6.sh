#!/usr/bin/env bash
# Launch the user examples against synthetic data in clean temporary output.
set -euo pipefail
if [[ $# != 1 ]]; then
  echo 'Usage: tools/check-raw-alpha6.sh BUILT_PACKAGE' >&2
  exit 2
fi
package=$(realpath -e "$1")
(cd "$package"; sha256sum --quiet -c SHA256SUMS)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
mkdir "$tmp/home"
cd "$tmp"
run() { env -i LANG=C PATH=/unavailable HOME="$tmp/home" "$@"; }
test "$(run "$package/bin/rattle-video-lab" --version)" = "Rattle Video Lab v0.1.0-alpha.6"
test "$(run "$package/bin/rattle-fanout" --version)" = "Rattle Video Lab Fan-Out v0.1.0-alpha.6"
run "$package/bin/rattle-video-lab" --input "$package/sample/sample-i420.yuv" \
  --output sample-output.nv12 --width 8 --height 4 --json
run "$package/bin/rattle-video-lab" --input "$package/sample/sample-i420.yuv" \
  --output gamma-output.nv12 --width 8 --height 4 \
  --luma-lut "$package/sample/gamma08.lut" --range-full --json
run "$package/bin/rattle-video-lab" --input "$package/sample/sample-4k-i420.yuv" \
  --output half.i420 --width 3840 --height 2160 --box2-center --json
run "$package/bin/rattle-fanout" --input "$package/sample/sample-4k-i420.yuv" \
  --output-dir fanout --chroma-center --json
sha256sum -c "$package/sample/expected-output.sha256"
cmp half.i420 fanout/half-1920x1080.i420

run "$package/bin/rattle-video-lab" --input "$package/sample/sample-left-4k.i420" \
  --output left-output.i420 --width 3840 --height 2160 --box2-left --json > left.json
python3 -c 'import json; out=json.load(open("left.json")); assert (out["status"],out["frames"],out["output"],out["chroma_location"])==("ok",1,"left-output.i420","left")'
sha256sum --strict -c "$package/sample/left-output.sha256"
if run "$package/bin/rattle-video-lab" --input "$package/sample/sample-left-4k.i420" \
  --output unexpected.i420 --width 3840 --height 2160 --box2-left --box2-center --json; then
  exit 2
fi
test ! -e unexpected.i420

test "$(run "$package/bin/rattle-pyramid" --version)" = "Rattle Video Lab Pyramid v0.1.0-alpha.6"
run "$package/bin/rattle-pyramid" --input "$package/sample/sample-4k-i420.yuv" \
  --output-dir pyramid --chroma-center --json > pyramid.json
python3 -c 'import json; o=json.load(open("pyramid.json")); assert (o["status"],o["frames"],o["half"],o["quarter"],o["error"])==("ok",2,"half-1920x1080.i420","quarter-960x540.i420",None)'
(cd pyramid; sha256sum --strict -c "$package/sample/pyramid-expected.sha256")
cmp pyramid/half-1920x1080.i420 half.i420
if run "$package/bin/rattle-pyramid" --input "$package/sample/sample-4k-i420.yuv" \
  --output-dir pyramid --chroma-center --json > collision.json; then exit 2; fi
python3 -c 'import json; o=json.load(open("collision.json")); assert o["error"]["code"]=="output_exists" and o["half"] is None and o["quarter"] is None'
(cd pyramid; sha256sum --strict -c "$package/sample/pyramid-expected.sha256")
run_bad_pyramid() {
    local expected=$1
    shift
    local rc=0
    run "$package/bin/rattle-pyramid" "$@" --json > malformed.json || rc=$?
    test "$rc" -eq "$expected"
    python3 -c 'import json; o=json.load(open("malformed.json")); assert o["status"]=="error" and o["half"] is None and o["quarter"] is None'
}
printf 'truncated' > truncated.i420
run_bad_pyramid 3 --input truncated.i420 --output-dir truncated --chroma-center
test ! -e truncated
run_bad_pyramid 2 --input "$package/sample/sample-4k-i420.yuv" --output-dir unlabelled
test ! -e unlabelled
(
  ulimit -f 1024
  run_bad_pyramid 6 --input "$package/sample/sample-4k-i420.yuv" --output-dir failed --chroma-center
)
test ! -e failed
python3 - "$package/bin/rattle-pyramid" <<'PY'
import json,os,pathlib,signal,subprocess,sys,time
repo=pathlib.Path.cwd()
source=repo/'interrupt.i420'
with source.open('wb') as f:
    f.truncate(128*12441600)
args=[sys.argv[1],'--input',str(source),'--output-dir','interrupted','--chroma-center','--json']
p=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        env={'LANG':'C','PATH':'/unavailable','HOME':str(repo/'home')})
try:
    end=time.monotonic()+4
    while p.poll() is None and not list(repo.glob('.rvl-pyramid.*')) and time.monotonic()<end:
        time.sleep(.001)
    assert p.poll() is None
    assert list(repo.glob('.rvl-pyramid.*')), 'parent did not stage'
    p.send_signal(signal.SIGTERM)
    out,err=p.communicate(timeout=4)
    assert p.returncode==130,(p.returncode,out,err)
    doc=json.loads(out)
    assert doc['error']['code']=='cancelled' and doc['half'] is None and doc['quarter'] is None
    assert not (repo/'interrupted').exists() and not list(repo.glob('.rvl-pyramid.*'))
finally:
    if p.poll() is None:
        p.kill()
        p.wait()
    source.unlink(missing_ok=True)
PY
