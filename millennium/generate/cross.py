"""Check each reported TT instant against the original vectors at TT +/- 1 ms."""

import numpy as np
from astro import lon, SPK
from datetime import datetime
import csv

with SPK.open("excerpt.bsp") as spk, open("predicted.csv") as f:
    data = list(csv.DictReader(f))
    for moon in [False, True]:
        rows = [e for e in data if (e["event"] == "朔") == moon]
        tt = np.array(
            [
                (datetime.fromisoformat(e["TT"]) - datetime(2000, 1, 1, 12)).total_seconds()
                / 86400
                for e in rows
            ]
        )
        w = np.array([int(e["index"]) for e in rows]) * (np.pi * 2 if moon else np.pi / 12)

        def value(t):
            y = lon(t, spk, moon)
            if moon:
                y -= lon(t, spk, False)
            return np.arctan2(np.sin(y - w), np.cos(y - w))

        lo = value(tt - 0.001 / 86400)
        hi = value(tt + 0.001 / 86400)
        print(
            moon,
            len(tt),
            "failures",
            np.count_nonzero(lo >= 0),
            np.count_nonzero(hi <= 0),
            "largest linearized time difference ms",
            max(abs((hi + lo) / (hi - lo))),
        )
        assert (lo < 0).all() and (hi > 0).all()
