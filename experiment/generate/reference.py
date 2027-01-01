import csv, datetime as dt
import numpy as np
from skyfield.api import load, load_file
from skyfield.framelib import ecliptic_frame

ts = load.timescale(builtin=True)
eph = load_file("de440s.bsp")
print(eph)
earth, sun, moon = [eph[key] for key in ("earth", "sun", "moon")]
names = "春分 清明 谷雨 立夏 小满 芒种 夏至 小暑 大暑 立秋 处暑 白露 秋分 寒露 霜降 立冬 小雪 大雪 冬至 小寒 大寒 立春 雨水 惊蛰".split()
start = dt.datetime(1972, 1, 1)
days = (start.replace(year=2100) - start).days
jd0 = ts.tt(1972, 1, 1).tt
offset = 69.184  # Window padding only. compute.py converts each event from TT with the offset then in effect.


def longitude(x, is_moon):
    y = earth.at(ts.tt_jd(jd0, x))

    def lon(obj):
        return y.observe(obj).apparent().frame_latlon(ecliptic_frame)[1].degrees

    s = lon(sun)
    return (lon(moon) - s) % 360 if is_moon else s % 360


rows = []
for is_moon in (True, False):
    step = 360 if is_moon else 15
    grid = np.linspace(0, days, (days + 4) // 5 + 1) + (offset - 28800) / 86400
    a = longitude(grid, is_moon)
    delta = np.diff(a) % 360
    assert np.all((delta > 0) & (delta < step))
    i = np.where((a[:-1] % step) + delta >= step)[0]
    targets = ((a[i] // step + 1) * step) % 360
    x = grid[i] + (step - a[i] % step) * np.diff(grid)[i] / delta[i]

    def error(x):
        return (longitude(x, is_moon) - targets + 180) % 360 - 180

    speed = delta[i] / np.diff(grid)[i]
    for j in range(5):
        err = error(x)
        if j == 1:
            speed = (error(x + 0.001) - err) / 0.001
        x -= err / speed
    assert np.all((x >= grid[i]) & (x < grid[i + 1]))
    assert np.all(error(x - 0.001 / 86400) < 0) and np.all(error(x + 0.001 / 86400) > 0)
    print(
        "moon" if is_moon else "term",
        len(x),
        "min/max gap (d)",
        min(np.diff(x)),
        max(np.diff(x)),
        "max residual seconds",
        max(abs(error(x) / speed)) * 86400,
    )
    for day, angle in zip(x, targets.astype(int)):
        tt = start + dt.timedelta(days=float(day))
        local = tt + dt.timedelta(seconds=28800 - offset)
        midnight = (local + dt.timedelta(hours=12)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        margin = (local - midnight).total_seconds()
        rows.append(
            [
                "moon" if is_moon else "term",
                "朔" if is_moon else names[angle // 15],
                angle,
                f"{jd0 + day:.9f}",
                tt.isoformat(timespec="microseconds"),
                local.isoformat(timespec="microseconds"),
                midnight.date(),
                f"{margin + offset:.6f}",
                f"{margin:.6f}",
            ]
        )
rows.sort(key=lambda row: row[4])
with open("events.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(
        "kind,name,angle_deg,jd_tt,tt,utc8_69_184,midnight_date,critical_tt_minus_utc_s,margin_s".split(
            ","
        )
    )
    w.writerows(rows)
