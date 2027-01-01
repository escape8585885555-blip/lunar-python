from astro import lon, SPK, np
import math, zlib
from pathlib import Path

with SPK.open("de442s.bsp") as k:
    for mode in ["solar", "moon"]:
        step = 0.5 if mode == "moon" else 1.0
        t = np.arange(-16600.0, 43400.0, step)
        period = 29.53058886 if mode == "moon" else 365.2422

        def angle(t):
            sun = lon(t, k)
            if mode == "moon":
                y = lon(t, k, True) - sun - 2 * np.pi * (t - 5.26) / period
            else:
                y = sun - (1.75347 + np.pi + 628.331965 / 36525 * t)
            return np.arctan2(np.sin(y), np.cos(y)) * 86400 * period / (2 * np.pi)

        x = np.concatenate([angle(v) for v in np.array_split(t, len(t) // 4000)])
        sample = np.random.default_rng(104729).uniform(-10228, 36525, 4096)
        np.savetxt(mode + ".check", np.column_stack((sample, angle(sample))))
        s = (np.minimum(t - t[0], t[-1] - t) / 6000).clip(0, 1)
        v = np.sin(s * np.pi / 2) ** 2
        window = v**4 * (1 + (1 - v) * (4 + (1 - v) * (10 + (1 - v) * 20)))
        n = int(65536 / step)
        f = np.fft.rfft(x * window, n=n) / n
        for scale in (1e7,):
            arr = np.rint(np.column_stack((f.real, f.imag)) * scale).astype("<i8")
            raw = (abs(arr) * 2 - (arr < 0)).astype("<i8").view("u1").reshape(-1, 8).T.tobytes()
            blob = zlib.compress(raw, 9)
            print(mode, scale, len(blob), flush=True)
            Path(mode + str(int(math.log10(scale))) + ".bin").write_bytes(blob)
