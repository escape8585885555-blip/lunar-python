from astro import *
from pathlib import Path
from datetime import datetime, timedelta
import csv, time

epoch = datetime(2000, 1, 1, 12)


def stamp(t):
    return epoch + timedelta(days=float(t), seconds=28800 - 69.184)


def reference(path, last):
    with SPK.open(path) as spk, open(path[:-4] + ".csv", "w") as out:
        print(spk, flush=True)
        wr = csv.writer(out)
        wr.writerow(["kind", "k", "tt", "utc8"])
        for moon in [False, True]:
            if moon:
                k = np.arange(330, 12725)
            else:
                k = np.arange(19 + 27 * 24, 19 + 1028 * 24)
            k = (
                k[k * 29.53058886 + 5.26 < ((datetime(last + 1, 1, 1) - epoch).days + 5)]
                if moon
                else k[: (last - 2026) * 24]
            )
            before = time.time()
            x = np.concatenate(
                [roots(c, spk, moon) for c in np.array_split(k, len(k) // 1500 + 1)]
            )
            n = 0
            for i, t in zip(k, x):
                d = stamp(t)
                if 2027 <= d.year <= last:
                    wr.writerow(
                        [
                            "moon" if moon else "term",
                            i,
                            "%.12f" % t,
                            d.isoformat(timespec="microseconds"),
                        ]
                    )
                    n += 1
            print(path, moon, n, time.time() - before, flush=True)


if __name__ == "__main__":
    reference("excerpt.bsp", 3027)
    reference("de442s.bsp", 2099)
