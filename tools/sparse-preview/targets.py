"""Research-only request lanes. Timing commands do not know oracle output PTS."""
from bisect import bisect_right
from fractions import Fraction
from pathlib import Path
import json,math

def group_request_ticks(tb, requests, metadata):
    assert tb==Fraction(metadata['time_base'])
    p=sorted(metadata['idr_anchors'],key=lambda k:k['pts'])
    assert p and p[0]['pts']==0 and all(a['pts']<b['pts'] for a,b in zip(p,p[1:]))
    pts=[x['pts'] for x in p]
    ticks=[math.ceil(x/tb) for x in requests]
    assert ticks and all(0<=i<2**53 for i in ticks) and all(x<y for x,y in zip(ticks,ticks[1:]))
    anchors=[p[bisect_right(pts,t)-1] for t in ticks]
    return ticks,anchors

def groups(ticks,anchors):
    out={}
    for t,a in zip(ticks,anchors):out.setdefault(a['pts'],[]).append(t)
    return out

def expression(ticks):
    # f_select uses input PTS and immediately preceding source-frame PTS,
    # not prior retained PTS; select only a threshold crossing per request.
    return '+'.join(f"gte(pts,{t})*if(isnan(prev_pts),1,lt(prev_pts,{t}))" for t in ticks)

REQUESTS_REAL=tuple(map(Fraction,['21/100','11/5','541/100','46/5','59/5','801/50','92/5']))
