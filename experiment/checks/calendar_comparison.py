"""One isolated process per profile. No global changes in the host interpreter."""

import math, datetime as dt, csv, sys, unittest, os
from lunar_python import LunarYear, Lunar, Solar
from lunar_python.util import ShouXingUtil as U
from bisect import bisect_right

epoch = dt.datetime(2000, 1, 1, 12)
D = dt.datetime.fromisoformat


def jd(x):
    return (D(x) - epoch).total_seconds() / 86400


def day(t):
    return (epoch + dt.timedelta(days=t)).date()


def rows(k):
    return list(csv.DictReader(open(k + ".csv")))


terms = rows("term")
moons = rows("moon")
from lunar_precision import events

# Use the runtime model for all injected instants. Keep DE440s only for grading.
compiled = {
    (e.name, e.index): e.beijing.replace(tzinfo=None).isoformat()
    for year in range(1972, 2100)
    for e in events(year)
}
for row in terms + moons:
    row["pure"] = compiled[row["name"], int(row["k"])]


def generate():
    m = {}
    for y in range(1971, 2101):
        for mm in LunarYear(y).getMonthsInYear():
            start = day(mm.getFirstJulianDay() - 2451545)
            length = mm.getDayCount()
            assert length in [29, 30]
            for n in range(length):
                d = start + dt.timedelta(days=n)
                if 1972 <= d.year <= 2099:
                    assert d not in m
                    m[d] = (mm.getYear(), mm.getMonth(), n + 1)
    assert len(m) == (dt.date(2100, 1, 1) - dt.date(1972, 1, 1)).days
    return m


orig = generate()


def install():
    # This runner reads only the integer event index and the independently computed pure result.
    for name, scale, items in [
        ("shuoHigh", 2 * math.pi, moons),
        ("qiHigh", math.pi / 12, terms),
        ("qiAccurate", math.pi / 12, terms),
    ]:
        mapping = {int(r["k"]): jd(r["pure"]) for r in items}
        before = getattr(U, name)

        def patched(w, mapping=mapping, before=before, scale=scale):
            k = round(w / scale)
            if k in mapping and abs(w - k * scale) < 1e-9:
                return mapping[k]
            return before(w)

        setattr(U, name, staticmethod(patched))
    LunarYear._LunarYear__CACHE_YEAR = None


install()
out = generate()
changed = [d for d in sorted(out) if orig[d] != out[d]]
print("dates", len(out), "changed", len(changed), changed[:1], changed[-1:], flush=True)
print(
    "leap starts identical",
    [d for d in orig if orig[d][1] < 0 and orig[d][2] == 1]
    == [d for d in out if out[d][1] < 0 and out[d][2] == 1],
)


def refday(r):
    return D(r["ref"]).date()


starts = list(map(refday, moons))
idx = lambda d: bisect_right(starts, d) - 1
mid = {idx(refday(r)) for r in terms if int(r["k"]) % 2 == 0}
win = [refday(r) for r in terms if r["name"] == "冬至"]
n = 0
for w, e in zip(win, win[1:]):
    i, j = idx(w), idx(e)
    assert j - i in (12, 13)
    leap = next(q for q in range(i + 1, j) if q not in mid) if j - i == 13 else None
    for q in range(i, j):
        num = (10 + q - i - (leap is not None and q >= leap)) % 12 + 1
        for a in range((starts[q + 1] - starts[q]).days):
            d = starts[q] + dt.timedelta(days=a)
            assert out[d] == (
                w.year + int(num < 11 or (num == 11 and q - i >= 12)),
                -num if leap == q else num,
                a + 1,
            ), (d, out[d], num)
            n += 1
print("rebuilt lunar days", n)


def rnd(d, seconds):
    return (d + dt.timedelta(seconds=seconds / 2)).replace(
        microsecond=0, **({"second": 0} if seconds == 60 else {})
    )


def check(d):
    l = Solar.fromYmd(d.year, d.month, d.day).getLunar()
    assert (l.getYear(), l.getMonth(), l.getDay()) == out[d]
    assert Lunar.fromYmd(*out[d]).getSolar().toYmd() == d.isoformat()


count = 0
for d in sorted(out):
    check(d)
    count += 1
print("roundtrips", count, flush=True)
ref = {refday(r): r for r in terms}
byyear = {}
seen = {}
for y in range(1971, 2101):
    for v in LunarYear(y).getJieQiJulianDays():
        sol = Solar.fromJulianDay(v)
        d = D(sol.toYmdHms()).date()
        if d not in ref:
            continue
        assert abs((v - 2451545 - jd(ref[d]["pure"])) * 86400) < 0.0001
        if d in seen:
            assert seen[d] == v
        seen[d] = v
assert len(seen) == 3072
for p, q in [(1972, 2011), (2012, 2026), (2026, 2099), (2027, 2099), (1972, 2099)]:
    vals = [
        (
            D(ref[d]["ref"]),
            epoch + dt.timedelta(days=v - 2451545),
            D(Solar.fromJulianDay(v).toYmdHms()),
            D(ref[d]["original"]),
        )
        for d, v in seen.items()
        if p <= d.year <= q
    ]
    print(
        "display",
        p,
        q,
        len(vals),
        "sec, raw minute, double minute, truncated minute, old second now wrong, old double minute now wrong",
        sum(rnd(r, 1) == s for r, t, s, o in vals),
        sum(rnd(r, 60) == rnd(t, 60) for r, t, s, o in vals),
        sum(rnd(r, 60) == rnd(s, 60) for r, t, s, o in vals),
        sum(rnd(r, 60) == s.replace(second=0) for r, t, s, o in vals),
        sum(rnd(r, 1) == rnd(o, 1) != s for r, t, s, o in vals),
        sum(rnd(r, 60) == rnd(rnd(o, 1), 60) != rnd(s, 60) for r, t, s, o in vals),
    )
