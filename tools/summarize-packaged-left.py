#!/usr/bin/env python3
"""Validate and tabulate file-to-file LEFT benchmark JSONL."""
from pathlib import Path
import json,statistics as st,sys
for file in sys.argv[1:]:
    x=[json.loads(r) for r in Path(file).read_text().splitlines()]
    s=x[-1]
    z={}
    for n in ('R',s['baseline']):
        y=[r for r in x[:-1] if r['lane']==n and r['phase']=='pair']
        assert len(y)==24
        assert [r['rep'] for r in y]==list(range(24))
        assert len({r['output_sha256'] for r in y})==1
        times=sorted(r['ns']/1e9 for r in y)
        z[n]={'median_s':st.median(times),'p95_s':times[22],'variance_s2':st.variance(times),
              'median_cpu_s':st.median(r['cpu_s'] for r in y),
              'median_rss_kib':st.median(r['rss_kib'] for r in y),
              'output_sha256':y[0]['output_sha256']}
    assert z['R']['output_sha256']==z[s['baseline']]['output_sha256']
    print(json.dumps({'result':s,'arms':z}))
