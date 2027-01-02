import numpy as np, erfa, math, time
import multiprocessing as mp
from jplephem.spk import SPK
from pathlib import Path

J = 2451545.0


def norm(x):
    return np.linalg.norm(x, axis=1)


def calc(t):
    k = SPK.open("excerpt.bsp")
    try:
        td = t + erfa.dtdb(J, t, 0.0, 0.0, 0.0, 0.0) / 86400

        def state(a, b, u):
            x, v = k[a, b].compute_and_differentiate(J, u)
            return x.T / erfa.DAU * 1000, v.T / erfa.DAU * 1000

        earth, vel = state(0, 3, td)
        e, v = state(3, 399, td)
        earth += e
        vel += v
        sun = state(0, 10, td)[0]
        dist = norm(sun - earth)
        vel /= erfa.DC
        bm = np.sqrt(1 - norm(vel) ** 2)
        mat = erfa.ecm06(J, t)
        nut = erfa.nut06a(J, t)[0]

        def angle(moon):
            te = td
            for _ in range(3):
                target = (
                    state(0, 3, te)[0] + state(3, 301, te)[0] if moon else state(0, 10, te)[0]
                )
                vec = target - earth
                te = td - norm(vec) / erfa.DC
            dirn = erfa.ab(vec / norm(vec)[:, None], vel, dist, bm)
            p = erfa.rxp(mat, dirn)
            return np.arctan2(p[:, 1], p[:, 0]) + nut

        a = angle(False)
        s = a - (1.75347 + np.pi + (628.331965 / 36525.0) * t)
        m = angle(True) - a - 2 * np.pi * (t - 5.26) / 29.53058886

        def wrap(v, period):
            return np.arctan2(np.sin(v), np.cos(v)) * 86400 * period / (2 * np.pi)

        return np.stack([wrap(s, 365.2422), wrap(m, 29.53058886)], axis=0)
    finally:
        k.close()


if __name__ == "__main__":
    begin = time.time()
    grid = np.arange(-4000, 389216, 0.5, dtype=float)
    probe = np.random.default_rng(17539).uniform(9861, 375110, 16384)
    for key, times in [("grid", grid), ("check", probe)]:
        with mp.Pool(3) as pool:
            v = np.hstack(pool.map(calc, np.array_split(times, math.ceil(times.size / 4000))))
        np.savez(key + ".npz", t=times, s=v[0], m=v[1])
        print(
            key,
            len(times),
            v.min(axis=1),
            v.max(axis=1),
            "elapsed",
            time.time() - begin,
            flush=True,
        )
