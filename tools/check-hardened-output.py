"""Defensive launcher checks; real engine for output, isolated fixture for signal handling."""
import json, os, pathlib, shutil, subprocess, sys, tempfile, time
launcher=pathlib.Path(sys.argv[1]).resolve(strict=True)
with tempfile.TemporaryDirectory(prefix="rvl-safe-check-") as directory:
    p=pathlib.Path(directory)
    s=p/"input.yuv";s.write_bytes(bytes(range(6))*3);o=p/"output.nv12"
    def args(binary, target, source=s):return [binary,"--input",source,"--output",target,"--width","2","--height","2","--json"]
    other=p/"different-input.yuv";other.write_bytes(bytes(range(210,216))*3)
    sources=[s,other]
    pair=[subprocess.Popen(args(launcher,o,source),stdout=subprocess.PIPE,stderr=subprocess.PIPE) for source in sources]
    codes=[]
    for proc in pair:
        stdout,_=proc.communicate(timeout=4);codes.append(proc.returncode)
        j=json.loads(stdout); assert j["status"]==("ok" if proc.returncode==0 else "error")
    assert sorted(codes)==[0,4]
    winner=sources[codes.index(0)].read_bytes()
    assert o.read_bytes()==winner
    link=p/"existing-link";link.symlink_to(o)
    assert subprocess.run(args(launcher,link),capture_output=True).returncode==4
    assert link.is_symlink() and o.read_bytes()==winner
    print("PASS simultaneous writers: exact winner, no overwrite; existing symlink not touched.")
    with open("/dev/full","wb") as bad_report:
        fail=subprocess.run(args(launcher,p/"report-fail.nv12"),stdout=bad_report,stderr=subprocess.PIPE,timeout=4)
    assert fail.returncode==7 and (p/"report-fail.nv12").read_bytes()==s.read_bytes()
    print("PASS failed report channel: exit 7; verified output retained.")
    tool=p/"fixture-bin";tool.mkdir()
    shutil.copyfile(launcher,tool/"rattle-video-lab");os.chmod(tool/"rattle-video-lab",0o700)
    marker=p/"fixture-exited";ready=p/"fixture-ready"
    fake=tool/"rvl-native-core"
    fake.write_text(f"""#!{sys.executable}
import signal,time
from pathlib import Path
def done(*args):
    Path({str(marker)!r}).write_text('parent loss signaled')
    raise SystemExit(0)
signal.signal(signal.SIGTERM,done)
Path({str(ready)!r}).write_text('ready')
while True:time.sleep(0.05)
""")
    fake.chmod(0o700)
    target=p/"cancelled.nv12"
    child=subprocess.Popen(args(tool/"rattle-video-lab",target),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    until=time.monotonic()+4
    while not ready.exists() and time.monotonic()<until:time.sleep(0.025)
    try:
        assert ready.exists()
    finally:
        child.terminate()
        child.wait(timeout=4)
    until=time.monotonic()+4
    while not marker.exists() and time.monotonic()<until:time.sleep(0.025)
    assert marker.exists() and not target.exists()
    assert not list(p.glob("*.tmp.*"))
    print("PASS parent cancellation: isolated test child got SIGTERM; no partial or named staging file.")
