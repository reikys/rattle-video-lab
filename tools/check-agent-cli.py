#!/usr/bin/env python3
"""Private alpha gate. Pass a real binary and a verified command manifest."""
import json
import math
import pathlib
import subprocess
import sys
import tempfile

if len(sys.argv) != 3:
    raise SystemExit("Usage: check-agent-cli.py BUILT_BINARY VERIFIED_COMMAND_MANIFEST")
binary=pathlib.Path(sys.argv[1]).resolve(strict=True)
manifest=json.loads(pathlib.Path(sys.argv[2]).read_text())
here=pathlib.Path(__file__).resolve().parent
codes={"invalid_usage":2,"unsupported_input":3,"output_exists":4,"io_error":5,"processing_failed":6}
def assert_document(record, code, expected=None):
    assert record["schema_version"] == 1
    assert set(record) == {"schema_version","status","output","frames","elapsed_ms","error"}
    ms=record["elapsed_ms"]
    assert ms is None or type(ms) in (float,int) and ms>=0 and math.isfinite(ms)
    frames=record["frames"]
    assert frames is None or type(frames) is int and frames>=0
    if code==0:
        assert record["status"]=="ok" and record["error"] is None and record["frames"]==3
        assert isinstance(record["output"], str) and record["output"]
    else:
        assert record["status"]=="error" and record["output"] is None
        error=record["error"]
        assert set(error)=={"code","message","remediation"}
        assert error["code"]==expected and codes[expected]==code
        assert all(isinstance(error[k],str) and error[k].strip() for k in ("message","remediation"))
with tempfile.TemporaryDirectory(prefix="rvl-cli-") as d:
    root=pathlib.Path(d)
    subprocess.run([sys.executable,str(here/"make-nv12-fixture.py"),d],stdout=subprocess.DEVNULL,check=True)
    source=root/"fixture-i420.yuv"; dest=root/"new.nv12"; report=root/"report.json"
    expected_bytes=(root/"expected-nv12.yuv").read_bytes()
    tokens={"{INPUT}":str(source),"{OUTPUT}":str(dest),"{REPORT}":str(report)}
    def run(name):
        args=[tokens.get(arg,arg) for arg in manifest[name]]
        return subprocess.run([str(binary),*args],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=12)
    for flag in ("--version","--help"):
        command=subprocess.run([str(binary),flag],stdin=subprocess.DEVNULL,capture_output=True,timeout=5)
        assert command.returncode==0 and command.stdout.strip(), flag
    out=run("file_success")
    assert out.returncode==0
    document=json.loads(out.stdout)
    assert_document(document,0)
    assert pathlib.Path(document["output"]).resolve()==dest
    assert dest.read_bytes()==expected_bytes
    old=dest.read_bytes()
    dupe=run("file_success")
    assert_document(json.loads(dupe.stdout),dupe.returncode,"output_exists")
    assert dest.read_bytes()==old
    dest.unlink()
    bad=run("unsupported")
    assert_document(json.loads(bad.stdout),bad.returncode,"unsupported_input")
    assert not dest.exists()
    raw=run("raw_with_report")
    assert raw.returncode==0 and raw.stdout==expected_bytes
    raw_report=report.read_text() if report.exists() else raw.stderr.decode("utf-8")
    assert_document(json.loads(raw_report),0)
    print("Actual candidate passed discovery, real bytes, structured errors, no clobber, and raw stdout isolation.")
