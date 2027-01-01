"""Run untouched upstream tests under isolated in-memory experiments.
Event replacements use no expected result, fixture name or calendar date.
The independent de442 column identifies the event via a multiple of 15°/360°.
"""

import csv
import datetime as dt
import math
import sys
import unittest
from lunar_python import Lunar, LunarYear, Solar
from lunar_python.util import ShouXingUtil as U

epoch = dt.datetime(2000, 1, 1, 12)
D = dt.datetime.fromisoformat
DAY = 86400
step = math.pi / 12


def jd(date):
    return (date - epoch).total_seconds() / DAY


def datetime_of(t):
    return epoch + dt.timedelta(days=t)


def read(path):
    with open(path, encoding="utf8") as stream:
        return list(csv.DictReader(stream))


terms, moons = read("term.csv"), read("moon.csv")
clock = [
    (
        float(line.split("=JD")[1].split()[0]) - Solar.J2000,
        float(line.split("TAI-UTC=")[1].split()[0]) + 32.184,
    )
    for line in open("tai.dat")
    if int(line.split()[0]) >= 1972
]


def tt_from_civil(t):
    utc = t - 1 / 3
    delta = next(s for d, s in reversed(clock) if utc >= d)
    return utc + delta / DAY


def civil_from_tt(t):
    delta = next(s for d, s in reversed(clock) if t >= d + s / DAY)
    return t + 1 / 3 - delta / DAY


def old_clock(t):
    return t - U.dtT(t) + 1 / 3


def refined(w):
    t = U.saLonT(w)
    for _ in range(4):
        t += (w - U.saLon(t, -1)) / U.ev(t)
    assert abs(U.saLon(t, -1) - w) < 1e-11
    return t * 36525


def event(r, mode):
    w = int(r["k"]) * step
    if mode == "model":
        return old_clock(tt_from_civil(jd(D(r["de442"]))))
    if mode == "refine":
        return old_clock(refined(w))
    if mode == "clock":
        return civil_from_tt(U.saLonT(w) * 36525)
    if mode == "full" or mode in ["accurate", "days", "moon"]:
        return jd(D(r["de442"]))
    raise ValueError(mode)


def attach(name, events, scale, mode):
    mapping = {int(r["k"]): event(r, mode) for r in events}
    old = getattr(U, name)

    def isolated(w):
        k = round(w / scale)
        if k in mapping and abs(w - k * scale) < 1e-9:
            return mapping[k]
        return old(w)

    setattr(U, name, staticmethod(isolated))


def install(mode):
    # Called exactly once, before any years are constructed.
    assert LunarYear._LunarYear__CACHE_YEAR is None
    if mode in ["full", "moon"]:
        attach("shuoHigh", moons, 2 * math.pi, mode)
    if mode in ["full", "days"]:
        attach("qiHigh", terms, step, mode)
    if mode in ["clock", "model", "refine", "full", "accurate"]:
        attach("qiAccurate", terms, step, mode)
    if mode not in ["base", "moon", "days", "clock", "model", "refine", "full", "accurate"]:
        raise ValueError(mode)


if __name__ == "__main__":
    name = sys.argv[1]
    install(name)
    print("profile", name, sys.version)
    suite = unittest.defaultTestLoader.discover("test", pattern="*Test.py")
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    print(
        "profile",
        name,
        "total",
        result.testsRun,
        "failures",
        len(result.failures),
        "errors",
        len(result.errors),
        "skips",
        len(result.skipped),
        "success",
        result.wasSuccessful(),
    )
    sys.exit(0 if result.wasSuccessful() else 1)
