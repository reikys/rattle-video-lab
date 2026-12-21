"""Route only the two verified dense-control families; fixed inputs from harness."""
import argparse
import importlib.util
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('ffmpeg','input','output'):p.add_argument('--'+n,required=True)
p.add_argument('--lane',required=True,choices=('stream42','stream31','group22','group41'))
a=p.parse_args()
fname='ffmpeg-dense-select.py' if a.lane.startswith('stream') else 'ffmpeg-dense-grouped.py'
spec=importlib.util.spec_from_file_location('dense_reference',Path(__file__).with_name(fname))
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
mod.run(a.ffmpeg,a.input,a.output,int(a.lane[-2]),int(a.lane[-1]))

