"""Run with -S. Compute every output *before* opening the independent reference files."""

import os, sys, time, csv, datetime as dt, statistics, math, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from bisect import bisect_right

t0 = time.perf_counter()
import lunar_precision as p
from lunar_precision.events import _TT_STEPS, _to_beijing, _STEPS

D = dt.datetime.fromisoformat
assert not {"lunar_python", "erfa", "skyfield", "numpy", "jplephem"} & set(sys.modules)
assert sys.flags.no_site
start = time.perf_counter()
for y in [1971, 2100, 2026.0, None, True]:
    try:
        p.events(y)
    except ValueError:
        pass
    else:
        raise AssertionError("year bounds")


def invalid(f, *args):
    try:
        f(*args)
    except (ValueError, TypeError):
        return
    raise AssertionError(args)


for i, boundary in enumerate(_TT_STEPS):
    target = D(_STEPS[i][0]) + dt.timedelta(hours=8)
    assert _to_beijing(boundary).replace(tzinfo=None) == target
    invalid(_to_beijing, boundary - dt.timedelta(microseconds=1))
    if i:
        assert _to_beijing(boundary - dt.timedelta(seconds=2)).replace(
            tzinfo=None
        ) == target - dt.timedelta(seconds=1)
for raw, sec, minute in [
    ("23:59:29.999999", "23:59:30", "23:59"),
    ("23:59:30", "23:59:30", "00:00"),
    ("23:59:59.500000", "00:00:00", "00:00"),
]:
    t = D("2024-12-31T" + raw)
    assert p.round_time(t, "second").strftime("%H:%M:%S") == sec
    assert p.round_time(t, "minute").strftime("%H:%M") == minute
invalid(p.round_time, D("2025-01-01"), "day")
ys = list(range(1972, 2100))
data = [e for y in ys for e in p.events(y)]
assert all(x.tt < y.tt for x, y in zip(data, data[1:]))
evtime = time.perf_counter()
assert len(data) == 4655
for key in (True, False):
    ns = [e.index for e in data if (e.name == "朔") == key]
    assert ns == list(range(ns[0], ns[-1] + 1))
ms = [m for y in ys[:-1] for m in p.months(y)]
assert all(x.first + dt.timedelta(days=x.length) == y.first for x, y in zip(ms, ms[1:]))
assert len(set((m.year, m.month) for m in ms)) == len(ms)
n = 0
days = {}
for m in ms:
    for d in range(m.length):
        day = m.first + dt.timedelta(days=d)
        answer = (m.year, m.month, d + 1)
        assert p.lunar_date(day) == answer and p.solar_date(*answer) == day
        days[day] = answer
        n += 1
assert len(days) == n
invalid(p.lunar_date, min(days) - dt.timedelta(days=1))
invalid(p.lunar_date, max(days) + dt.timedelta(days=1))
invalid(p.solar_date, 2057, 8, 31)
invalid(p.solar_date, 2020, 0, 1)
assert p.solar_date(2057, 8, 30) == dt.date(2057, 9, 28)
assert p.solar_date(2097, 6, 30) == dt.date(2097, 8, 7)
assert p.solar_date(2033, -11, 1) == dt.date(2033, 12, 22)
print(
    "python",
    sys.version.split()[0],
    "import_sec",
    round(start - t0, 4),
    "cold_full_range_sec",
    round(evtime - start, 4),
)
print(
    "months",
    len(ms),
    "leap",
    sum(m.month < 0 for m in ms),
    "dates",
    min(days),
    max(days),
    "roundtrips",
    n,
)
print(
    "UTC offsets",
    len(_TT_STEPS),
    "boundaries checked, direct rounding and out of range checks passed",
)
with open("computed.csv", "w", encoding="utf8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["name", "k", "tt", "beijing", "second", "minute"])
    w.writerows(
        (e.name, e.index, e.tt, e.beijing, e.rounded("second"), e.rounded("minute"))
        for e in data
    )
print("computed CSV", hashlib.sha256(Path("computed.csv").read_bytes()).hexdigest())
if not os.path.exists("term.csv"):
    sys.exit(0)
allrows = {}


def rnd(t, n):
    # independent integer comparison on civil timeline
    u = t - dt.datetime(1970, 1, 1)
    return ((u.days * 86400 + u.seconds) * 1000000 + u.microseconds + n * 500000) // (
        n * 1000000
    )


def us(t):
    return abs(t.days * 86400000000 + t.seconds * 1000000 + t.microseconds)


with (
    open("comparison.csv", "w", encoding="utf8", newline="") as fp,
    open("summary.csv", "w", encoding="utf8", newline="") as sf,
):
    w = csv.writer(fp)
    w.writerow(
        "name index original de440s_skyfield de442s_erfa pure old_abs_us new_abs_us vs_de442_us same_second same_minute same_date".split()
    )
    s = csv.writer(sf)
    s.writerow(
        "type first_year last_year count mean_abs_ms max_abs_ms max_vs_de442_ms strict_improvements sec_equal minute_equal date_equal new_sec_misses new_minute_misses".split()
    )
    for name in ("term", "moon"):
        source = list(csv.DictReader(open(name + ".csv", encoding="utf8")))
        allrows[name] = source
        subset = [e for e in data if (e.name == "朔") == (name == "moon")]
        assert len(source) == len(subset)
        stats = []
        for r, e in zip(source, subset):
            assert (int(r["k"]), r["name"]) == (e.index, e.name)
            old, ref, high = map(D, (r["original"], r["ref"], r["de442"]))
            got = e.beijing.replace(tzinfo=None)
            assert got.year == ref.year
            exact = us(got - ref)
            delta = us(got - high)
            tests = [
                rnd(ref, i) == rnd(e.rounded(unit).replace(tzinfo=None), i)
                for unit, i in [("second", 1), ("minute", 60)]
            ]
            eq = got.date() == ref.date()
            assert exact < us(old - ref) and tests[1] and eq
            stats.append(
                (
                    got.year,
                    exact,
                    delta,
                    exact < us(old - ref),
                    *tests,
                    eq,
                    not tests[0] and rnd(old, 1) == rnd(ref, 1),
                    not tests[1] and rnd(old, 60) == rnd(ref, 60),
                )
            )
            w.writerow(
                (e.name, e.index, old, ref, high, got, us(old - ref), exact, delta, *tests, eq)
            )
            if not all(tests) or not eq or exact >= us(old - ref):
                print("inspect", e.name, ref, got, exact, us(old - ref), tests, eq)
        for a, b in [(1972, 2011), (2012, 2026), (2026, 2099), (2027, 2099), (1972, 2099)]:
            rows = [x for x in stats if a <= x[0] <= b]
            cols = list(zip(*rows))
            row = (
                name,
                a,
                b,
                len(rows),
                round(statistics.mean(cols[1]) / 1000, 6),
                max(cols[1]) / 1000,
                max(cols[2]) / 1000,
                *[sum(z) for z in cols[3:]],
            )
            print(*row)
            s.writerow(row)
# Rebuild months from independent reference days, delineated by the winter solstice.
refday = lambda q: D(q["ref"]).date()
starts = list(map(refday, allrows["moon"]))
index = lambda d: bisect_right(starts, d) - 1
zs = [index(refday(v)) for v in allrows["term"] if v["name"] == "冬至"]
major = {index(refday(v)) for v in allrows["term"] if int(v["k"]) % 2 == 0}
checked = 0
for y, (a, b) in enumerate(zip(zs, zs[1:]), 1972):
    extra = next((q for q in range(a + 1, b) if q not in major), None) if b - a == 13 else None
    for q in range(a, b):
        counted = q - a - int(extra is not None and q >= extra)
        number = (10 + counted) % 12 + 1
        for j in range((starts[q + 1] - starts[q]).days):
            assert days[starts[q] + dt.timedelta(days=j)] == (
                y + (10 + counted) // 12,
                -number if q == extra else number,
                j + 1,
            )
            checked += 1
assert checked == n == 46392
print("PASS independent civil-day reconstruction", checked)
