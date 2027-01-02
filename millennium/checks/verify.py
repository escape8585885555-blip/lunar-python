"""No site packages. All event calculations precede opening reference files."""

from datetime import datetime, timedelta, date
from pathlib import Path
from statistics import mean
import sys, csv, time

if not __debug__:
    raise RuntimeError("Run without -O")

begin = time.perf_counter()
sys.path.insert(0, str(Path("Millennium.pyz").resolve()))
import lunar_precision as p

D = datetime.fromisoformat
zero = D("2000-01-01 12:00:00")
offset = timedelta(seconds=28800 - 69.184)


def read(t):
    return t.replace(tzinfo=None)


def us(a, b):
    return round((a - b).total_seconds() * 1e6)


def sec(t):
    return (t + timedelta(microseconds=500000)).replace(microsecond=0)


def minute(t):
    return (t + timedelta(seconds=30)).replace(microsecond=0, second=0)


def testbounds():
    for y in [2026, 3028, 2100.1, True]:
        try:
            p.events(y)
        except ValueError:
            continue
        raise AssertionError(y)


testbounds()
yrs = range(2027, 3028)
p.events(3027)
print("cold_seconds", time.perf_counter() - begin)
if sys.platform.startswith("linux"):
    import resource

    print("process_maxrss_kib_linux", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
ev = [e for year in yrs for e in p.events(year)]
print("all_seconds", time.perf_counter() - begin, len(ev))
assert all(e.tt < f.tt for e, f in zip(ev, ev[1:]))
assert not set(sys.modules) & {"numpy", "skyfield", "erfa", "jplephem", "lunar_python"}
assert len(ev) == 36405
series = {k: [e for e in ev if (e.name == "朔") == (k == "moon")] for k in ["term", "moon"]}
for typ, items in series.items():
    assert [e.index for e in items] == list(range(items[0].index, items[-1].index + 1))
    assert all(e.tt + offset == read(e.beijing) for e in items)
with open("predicted.csv", "w", encoding="utf8", newline="") as fp:
    w = csv.writer(fp)
    w.writerow(["event", "index", "TT", "UTC+8_at_69.184s", "nearest_minute"])
    for e in ev:
        w.writerow([e.name, e.index, e.tt, e.beijing, e.rounded("minute")])


def rows(f):
    r = list(csv.DictReader(open(f + ".csv")))
    return {k: [D(e["utc8"]) for e in r if e["kind"] == k] for k in series}


def check(label, f, since, until):
    r = rows(f)
    for kind, items in series.items():
        assert len([e for e in items if since <= e.beijing.year <= until]) == len(r[kind])
        allr = list(zip(items, r[kind]))
        done = set()
        for start, end in [
            (2027, 2099),
            (2028, 2327),
            (2028, 2527),
            (2028, 3027),
            (2027, until),
            (2327, 2327),
            (2527, 2527),
            (3027, 3027),
        ]:
            if end > until or (start, end) in done:
                continue
            done.add((start, end))
            pairs = [(read(e.beijing), t) for e, t in allr if start <= e.beijing.year <= end]
            delta = [abs(us(x, y)) for x, y in pairs]
            row = [
                label,
                kind,
                start,
                end,
                len(delta),
                round(mean(delta) / 1000, 6),
                round(max(delta) / 1000, 6),
                sum(sec(x) != sec(y) for x, y in pairs),
                sum(minute(x) != minute(y) for x, y in pairs),
                sum(x.date() != y.date() for x, y in pairs),
            ]
            if start == 2028 or (start == 2027 and end == until):
                print(*row)
            summary.writerow(row)
        for e, t in allr:
            x = read(e.beijing)
            assert abs(us(x, t)) < 120e6
            if x.date() != t.date() or minute(x) != minute(t):
                exceptions.writerow(
                    [label, e.name, e.index, x, t, us(x, t), x.date() != t.date()]
                )


with (
    open("summary.csv", "w", newline="") as f,
    open("exceptions.csv", "w", newline="", encoding="utf8") as g,
):
    summary = csv.writer(f)
    summary.writerow(
        "comparison kind start end count mean_abs_ms max_abs_ms different_seconds different_minutes different_days".split()
    )
    exceptions = csv.writer(g)
    exceptions.writerow(
        "comparison event index candidate reference delta_us different_day".split()
    )
    check("DE441-ERFA", "excerpt", 2027, 3027)
    check("DE441-Skyfield", "ind-full", 2027, 3027)
    check("DE440-Skyfield", "ind-de440", 2027, 2649)
    check("DE442s-ERFA", "de442s", 2027, 2099)
# Calendar cross-check on the full solstice intervals
from bisect import bisect_right

ref = rows("ind-full")
starts = [t.date() for t in ref["moon"]]
idx = lambda day: bisect_right(starts, day) - 1
winter = [idx(d.date()) for d in ref["term"][23::24]]
major = {idx(d.date()) for i, d in enumerate(ref["term"]) if i % 2}
cnt = roundtrips = leaps = 0
for y, (a, b) in enumerate(zip(winter, winter[1:]), 2027):
    assert b - a in (12, 13)
    leap = next(j for j in range(a + 1, b) if j not in major) if b - a == 13 else None
    for i in range(a, b):
        z = i - a - int(leap is not None and i >= leap) + 10
        m = 1 + z % 12
        for j in range((starts[i + 1] - starts[i]).days):
            d = starts[i] + timedelta(days=j)
            got = p.lunar_date(d)
            assert got == (y + z // 12, -m if i == leap else m, j + 1), (d, got)
            assert p.solar_date(*got) == d
            roundtrips += 1
        cnt += 1
        leaps += int(i == leap)
print(
    "months leaps verified_days range",
    cnt,
    leaps,
    roundtrips,
    starts[winter[0]],
    starts[winter[-1]] - timedelta(days=1),
)
print("year examples")
for y in [2327, 2527, 3027]:
    print(
        y,
        "spring equinox",
        next(e.beijing for e in p.events(y) if e.name == "春分"),
        "lunar new year",
        p.solar_date(y, 1, 1),
    )
from lunar_precision.angles import _residual
import struct, zipfile

with zipfile.ZipFile("check.npz") as z:

    def get(key):
        b = z.read(key + ".npy")
        assert b.startswith(b"\x93NUMPY\x01") and b"<f8" in b[:120]
        return [
            x[0] for x in struct.iter_unpack("<d", b[10 + int.from_bytes(b[8:10], "little") :])
        ]

    t = get("t")
    for key, name in [("s", "solar"), ("m", "moon")]:
        diffs = [abs(_residual(name, u) - v) * 1000 for u, v in zip(t, get(key))]
        print(name, "offgrid", len(diffs), mean(diffs), max(diffs))
        assert len(diffs) == 16384 and max(diffs) < 1


def gap(x, y):
    return abs((x - y + 180) % 360 - 180)


vals = []
for e in ev:
    sun, phase = p.longitude_tt(e.tt)
    vals.append(gap(phase, 0) if e.name == "朔" else gap(sun, e.index * 15 % 360))
print("max angular mismatch at rounded TT (degrees)", max(vals))
assert max(vals) < 1e-8
for d in [date(2027, 11, 27), date(3027, 12, 20)]:
    try:
        p.lunar_date(d)
    except ValueError:
        continue
    raise AssertionError(d)
for y in (2327, 2527, 3027):
    print(y, "terms and moons", len(p.events(y)), p.longitude_tt(datetime(y, 1, 1, 12)))
