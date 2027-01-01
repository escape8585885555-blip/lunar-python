"""Compare rounding once from the timestamp with a second -> minute cascade."""

import csv
from datetime import datetime, timedelta
from statistics import mean


def rounded(t, unit):
    result = t + timedelta(seconds=unit / 2)
    return result.replace(microsecond=0, second=0 if unit == 60 else result.second)


data = list(csv.DictReader(open("comparison.csv", encoding="utf8")))
for name, rows in [
    ("solar terms", [x for x in data if x["name"] != "朔"]),
    ("new moons", [x for x in data if x["name"] == "朔"]),
]:
    print(name)
    for start, end in [(1972, 2011), (2012, 2026), (2026, 2099), (2027, 2099), (1972, 2099)]:
        selected = [x for x in rows if start <= int(x["pure"][:4]) <= end]
        ref = [datetime.fromisoformat(x["de440s_skyfield"]) for x in selected]
        for key in ["original", "pure"]:
            values = [datetime.fromisoformat(x[key]) for x in selected]
            direct = sum(rounded(t, 60) == rounded(r, 60) for t, r in zip(values, ref))
            twice = sum(
                rounded(rounded(t, 1), 60) == rounded(r, 60) for t, r in zip(values, ref)
            )
            gaps = [abs((t - r).total_seconds()) for t, r in zip(values, ref)]
            print(
                start,
                end,
                key,
                "count",
                len(selected),
                "nearest minute",
                direct,
                "via seconds",
                twice,
                "mean/max s",
                mean(gaps),
                max(gaps),
            )
    if name == "solar terms":
        print("Rounded-minute mismatches after first rounding to the second (2026–2099)")
        for x in rows:
            t = datetime.fromisoformat(x["pure"])
            if 2026 <= t.year <= 2099 and rounded(rounded(t, 1), 60) != rounded(t, 60):
                print(x["name"], t, rounded(t, 60).time(), rounded(rounded(t, 1), 60).time())
