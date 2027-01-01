"""Read neither reference files nor solar/lunar fixture files before computation."""

import sys, datetime as dt, csv, statistics, hashlib
from pathlib import Path

sys.path.insert(0, "LunarPrecision.pyz")
from lunar_precision import events, lunar_date, solar_date

all_ev = [e for y in range(1972, 2100) for e in events(y)]
assert len(all_ev) == 4655
assert not set(sys.modules) & {"numpy", "skyfield", "erfa", "jplephem", "lunar_python"}

for name in ["term", "moon"]:
    a = [e for e in all_ev if (e.name == "朔") == (name == "moon")]
    rows = list(csv.DictReader(open(name + ".csv", encoding="utf8")))
    assert len(a) == len(rows)
    for p, q in [(1972, 2099), (2026, 2099)]:
        sec = minute = day = improve = count = match442 = 0
        errors = []
        for e, r in zip(a, rows):
            if not p <= e.beijing.year <= q:
                continue
            assert e.name == r["name"] and e.index == int(r["k"])
            count += 1
            b = e.beijing.replace(tzinfo=None)
            ref, old, direct = [
                dt.datetime.fromisoformat(r[k]) for k in ["ref", "original", "de442"]
            ]
            roundsec = lambda t: (t + dt.timedelta(seconds=0.5)).replace(microsecond=0)
            roundmin = lambda t: (t + dt.timedelta(seconds=30)).replace(microsecond=0, second=0)
            day += int(b.date() == ref.date())
            sec += int(e.rounded("second").replace(tzinfo=None) == roundsec(ref))
            minute += int(e.rounded("minute").replace(tzinfo=None) == roundmin(ref))
            improve += int(abs(b - ref) < abs(old - ref))
            match442 += int(
                (b.date(), roundsec(b), roundmin(b))
                == (direct.date(), roundsec(direct), roundmin(direct))
            )
            errors.append(abs((b - direct).total_seconds()) * 1e6)
        print(
            name,
            p,
            q,
            "N",
            count,
            "days",
            day,
            "seconds",
            sec,
            "minutes",
            minute,
            "improved",
            improve,
            "all displays vs direct DE442",
            match442,
            "max difference us",
            max(errors),
        )
        assert count == day == minute == improve == match442
        assert max(errors) < 50
print("Passed standalone zipapp reproduction")
