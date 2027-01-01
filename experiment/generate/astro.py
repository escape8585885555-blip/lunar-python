import numpy as np, erfa
from jplephem.spk import SPK
from math import pi

j0 = 2451545.0


def norm(x):
    return np.linalg.norm(x, axis=1)


def lon(t, spk=None, moon=False):
    tdb = t + erfa.dtdb(j0, t, 0.0, 0.0, 0.0, 0.0) / 86400
    if spk:

        def state(a, b, u):
            x, v = spk[a, b].compute_and_differentiate(j0, u)
            return x.T / erfa.DAU * 1000, v.T / erfa.DAU * 1000

        earth, vel = state(0, 3, tdb)
        e, v = state(3, 399, tdb)
        earth += e
        vel += v
        sun = state(0, 10, tdb)[0]
        dist = norm(sun - earth)
        tau = np.zeros_like(t)
        for _ in range(3):
            te = tdb - tau
            target = state(0, 3, te)[0] + state(3, 301, te)[0] if moon else state(0, 10, te)[0]
            vec = target - earth
            tau = norm(vec) / erfa.DC
    else:
        assert not moon
        h, b = erfa.epv00(j0, tdb)
        dist = norm(h["p"])
        vel = b["v"]
        hr, br = erfa.epv00(j0, tdb - dist / erfa.DC)
        vec = br["p"] - hr["p"] - b["p"]
    v = vel / erfa.DC
    dirn = erfa.ab(vec / norm(vec)[:, None], v, dist, np.sqrt(1 - norm(v) ** 2))
    p = erfa.rxp(erfa.pnm06a(j0, t), dirn)
    eps = erfa.obl06(j0, t) + erfa.nut06a(j0, t)[1]
    return np.arctan2(p[:, 1] * np.cos(eps) + p[:, 2] * np.sin(eps), p[:, 0])


def roots(k, spk=None, moon=False):
    w = k * (2 * pi if moon else pi / 12)
    t = k * 29.53058886 + 5.26 if moon else (w - 1.75347 - pi) / 628.331965 * 36525
    speed = 2 * pi / 29.53 if moon else 2 * pi / 365.2422
    for step in range(9):
        y = lon(t, spk, moon) - w
        if moon:
            y -= lon(t, spk)
        error = np.arctan2(np.sin(y), np.cos(y))
        if np.max(abs(error / speed)) * 86400 < 0.0003:
            return t
        if step > 0:
            speed = np.divide(
                error - last,
                t - prev,
                out=np.broadcast_to(speed, t.shape).copy(),
                where=abs(t - prev) > 1e-7,
            )
        prev, last = t, error
        t = t - error / speed
    raise ValueError("did not converge")
