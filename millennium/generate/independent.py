from skyfield.api import load, load_file
from skyfield.framelib import ecliptic_frame
from datetime import datetime, timedelta
import numpy as np, csv, time

ts = load.timescale(builtin=True)
epoch = datetime(2000, 1, 1, 12)
offset = timedelta(seconds=28800 - 69.184)


def loop(kernel, end):
    start = time.time()
    eph = load_file(kernel + ".bsp")
    earth, sun, moon = [eph[k] for k in ("earth", "sun", "moon")]
    with open("ind-" + kernel + ".csv", "w") as f:
        w = csv.writer(f)
        w.writerow(["kind", "utc8"])
        for y in range(2027, end, 50):
            a, b = [
                (datetime(year, 1, 1) - epoch - offset).total_seconds() / 86400
                for year in (y, min(y + 50, end))
            ]

            def lon(t, flag):
                observer = earth.at(ts.tt_jd(2451545.0, t))

                def ang(body):
                    return (
                        observer.observe(body)
                        .apparent()
                        .frame_latlon(ecliptic_frame)[1]
                        .degrees
                    )

                return (ang(moon) - ang(sun)) % 360 if flag else ang(sun) % 360

            for flag in (False, True):
                step = 360 if flag else 15
                u = np.linspace(a, b, int((b - a) / 5) + 2)
                x = lon(u, flag)
                delta = np.diff(x) % 360
                assert np.all((delta > 0) & (delta < step))
                i = np.where(x[:-1] % step + delta >= step)[0]
                targets = (np.floor(x[i] / step) + 1) * step % 360
                dt = np.diff(u)[i]
                t = u[i] + (step - x[i] % step) * dt / delta[i]

                def error(t):
                    return (lon(t, flag) - targets + 180) % 360 - 180

                rate = delta[i] / dt
                for j in range(5):
                    err = error(t)
                    if j == 1:
                        rate = (error(t + 0.001) - err) / 0.001
                    t -= err / rate
                assert np.all((t >= u[i]) & (t < u[i + 1]))
                assert np.all(error(t - 0.001 / 86400) < 0) and np.all(
                    error(t + 0.001 / 86400) > 0
                )
                for z in t:
                    w.writerow(
                        [
                            "moon" if flag else "term",
                            (epoch + timedelta(days=float(z)) + offset).isoformat(
                                timespec="microseconds"
                            ),
                        ]
                    )
            print(kernel, y, round(time.time() - start, 1), flush=True)


loop("full", 3028)
loop("de440", 2650)
