"""Independently locate new moons without seeds from lunar-python."""
from datetime import datetime, timedelta
import csv
from pathlib import Path
import sys
import numpy as np
import erfa
from skyfield.api import load, load_file
from skyfield.framelib import ecliptic_frame
from elp import S, ARC

inputs, out = map(Path, sys.argv[1:3])
ts = load.timescale(builtin=True)
eph = load_file(str(inputs.resolve()/'de440s.bsp'))
earth, sun, moon = [eph[key] for key in ('earth','sun','moon')]
epoch = datetime(2000,1,1,12)
start = datetime(1972,1,1)
jd0 = ts.tt(1972,1,1).tt
days = (datetime(2100,1,1)-start).days


def positions(x, jd=jd0, degrees=False):
    observer = earth.at(ts.tt_jd(jd,x))
    def longitude(obj):
        a = observer.observe(obj).apparent().frame_latlon(ecliptic_frame)[1]
        return a.degrees if degrees else a.radians
    return longitude(sun), longitude(moon)


def angle(x):
    s, m = positions(x, degrees=True)
    return (m-s) % 360


# Bracket each wrap before using a local secant / finite difference iteration.
grid = np.linspace(0,days,(days+4)//5+1) + (69.184-28800)/86400
a = angle(grid)
delta = np.diff(a) % 360
assert np.all((delta>0) & (delta<360))
i = np.where(a[:-1]+delta >= 360)[0]
rate = delta[i] / np.diff(grid)[i]
x = grid[i]+(360-a[i])*np.diff(grid)[i]/delta[i]


def error(x):
    return (angle(x)+180)%360-180


for j in range(5):
    if j == 1:
        rate = (error(x+.001)-error(x-.001))/.002
    x -= error(x)/rate
assert np.all((x>=grid[i]) & (x<grid[i+1]))
assert np.all(error(x-.001/86400)<0) and np.all(error(x+.001/86400)>0)
assert len(x)==1583 and min(np.diff(x))>29 and max(np.diff(x))<30
times = [start+timedelta(days=float(v)) for v in x]
T = np.array([(u-epoch).total_seconds()/86400 for u in times])
k = np.rint((T-5.26)/29.53058886).astype(int)
assert list(k) == list(range(-346,1237))
s, m = positions(T,2451545.)
psi = erfa.nut06a(2451545.,T)[0]
def arc(v):
    return np.arctan2(np.sin(v),np.cos(v))/ARC
def series(fn):
    return np.array([fn(t) for t in (T/36525).tolist()])

# Common nutation term for the separate longitudes; cancels in elongation.
em = arc(series(lambda t:S.mLon(t,-1)-3.4e-6)+psi-m)
def solar(n):
    return arc(series(lambda t:S.eLon(t,n)+S.gxcSunLon(t)+np.pi)+psi-s)
e0, e1 = solar(60), solar(-1)
assert np.max(abs(arc(m-s))) < .00002
clock = ts.tt_jd(2451545.,T).utc_datetime()
with out.open('x',newline='') as f:
    w=csv.writer(f,lineterminator=chr(10))
    w.writerow(['k','ref_tt','utc8_scenario','moon_arcsec','sun60_arcsec','sunfull_arcsec'])
    for idx,tt,c,b,d,e in zip(k,times,clock,em,e0,e1,strict=True):
        local = (c+timedelta(hours=8)).replace(tzinfo=None)
        w.writerow([idx,tt.isoformat(sep=' ',timespec='microseconds'),
                    local.isoformat(sep=' ',timespec='microseconds'),
                    *[f'{v:.10f}' for v in (b,d,e)]])
print('DE440s:',len(times),'TT roots bracketed within 1 ms')
