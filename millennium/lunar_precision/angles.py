"""Continuous TT model, DE441 geometric positions corrected for apparent longitude."""

from array import array
from cmath import exp
from functools import lru_cache
from hashlib import sha256
from math import comb, floor, tau, pi
from pkgutil import get_data
from struct import iter_unpack
from bz2 import decompress
from .metadata import MODELS

_FIRST = -4000
_RATE = 628.331965 / 36525
_PERIOD = 29.53058886
_EPOCH = 5.26
_N = 32
_WEIGHTS = tuple((-1) ** i * comb(_N - 1, i) for i in range(_N))


def _fft(v, roots, stride=1):
    if len(v) == 1:
        return v
    a = _fft(v[::2], roots, 2 * stride)
    b = _fft(v[1::2], roots, 2 * stride)
    for i, y in enumerate(b):
        x = a[i]
        y *= roots[i * stride]
        a[i], b[i] = x + y, x - y
    return a + b


def _real(c):
    # One complex inverse transform of length N/2 gives the even and odd samples.
    m = len(c) - 1
    for j in range(m // 2 + 1):
        r = 1j * exp(1j * pi * j / m)
        x, y = c[j], c[m - j]
        c[j] = x + y.conjugate() + r * (x - y.conjugate())
        if j:
            c[m - j] = y + x.conjugate() + r.conjugate() * (y - x.conjugate())
    c.pop()
    # N/2 = 3 * 2**p. Split into three power-of-two transforms.
    q = m // 3
    roots = [exp(1j * tau * j / q) for j in range(q // 2)]
    a, b, d = (_fft(c[k::3], roots) for k in range(3))
    c.clear()
    z = exp(1j * tau / 3)
    out = array("d", [0.0]) * (2 * m)
    for j, x in enumerate(a):
        r = exp(1j * tau * j / m)
        y, w = b[j] * r, d[j] * r * r
        for i, f in enumerate(
            (x + y + w, x + z * y + z.conjugate() * w, x + z.conjugate() * y + z * w)
        ):
            n = 2 * (j + i * q)
            out[n], out[n + 1] = f.real, f.imag
    return out


@lru_cache(maxsize=2)
def _grid(name):
    scale, step, digest = MODELS[name]
    data = get_data(__package__, name + ".bin")
    if data is None or sha256(data).hexdigest() != digest:
        raise ValueError("Model data mismatch")
    width = int(393216 / step) + 2
    planes = decompress(data)
    if len(planes) != 8 * width:
        raise ValueError("Invalid model length")
    raw = bytearray(len(planes))
    for j in range(8):
        raw[j::8] = planes[j * width : (j + 1) * width]
    del planes
    # Undo zigzag coding, then the two finite differences between adjacent bins.
    re = im = dr = di = 0
    c = []
    for a, b in iter_unpack("<QQ", raw):
        dr += (a >> 1) ^ -(a & 1)
        di += (b >> 1) ^ -(b & 1)
        re += dr
        im += di
        c.append(complex(re / scale, im / scale))
    del raw
    return _real(c)


def _residual(name, t):
    """Interpolate a phase residual in equivalent seconds of mean motion."""
    if not 9600 <= t <= 375600:
        raise ValueError("TT outside interpolable interval")
    table = _grid(name)
    u = (t - _FIRST) / MODELS[name][1]
    base = floor(u) + 1 - _N // 2
    x = u - base
    if x == int(x):
        return table[base + int(x)]
    num = den = 0.0
    for i, w in enumerate(_WEIGHTS):
        ratio = w / (x - i)
        num += ratio * table[base + i]
        den += ratio
    return num / den


def _root(name, mean, factor):
    # Secant steps in seconds relative to the mean crossing.
    x, g = 0.0, factor * _residual(name, mean)
    y = -g
    for _ in range(10):
        t = mean + y / 86400
        f = y + factor * _residual(name, t)
        if abs(f) < 3e-6:
            return t
        if f == g:
            break
        x, g, y = y, f, y - f * (y - x) / (f - g)
    raise ArithmeticError("Could not solve angular crossing")


def solar_tt(k):
    """Apparent solar longitude k * 15 degrees. TT day offset from J2000."""
    if type(k) is not int or not 667 <= k <= 24690:
        raise ValueError("Solar index outside 2027..3027")
    return _root("solar", (k * (pi / 12) - 1.75347 - pi) / _RATE, tau / (365.2422 * _RATE))


def moon_tt(k):
    """Zero Moon-Sun elongation. Lunation zero is January 2000."""
    if type(k) is not int or not 334 <= k <= 12714:
        raise ValueError("Lunation outside 2027..3027")
    return _root("moon", _EPOCH + k * _PERIOD, 1.0)


def longitude_tt(tt):
    """Apparent solar longitude and Moon-minus-Sun longitude in degrees.
    Input is an unzoned TT datetime, not the local civil reading.
    """
    from datetime import datetime

    if not isinstance(tt, datetime) or tt.tzinfo is not None or not 2027 <= tt.year <= 3027:
        raise ValueError("Expected an unzoned TT datetime in 2027..3027")
    t = (tt - datetime(2000, 1, 1, 12)).total_seconds() / 86400
    sun = (1.75347 + pi + _RATE * t) / tau + _residual("solar", t) / (86400 * 365.2422)
    phase = (t - _EPOCH + _residual("moon", t) / 86400) / _PERIOD
    return (sun % 1) * 360, (phase % 1) * 360
