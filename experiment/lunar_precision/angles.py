"""Uniform time-grid models of apparent solar longitude and Moon-Sun elongation."""
from array import array
from cmath import exp
from functools import lru_cache
from hashlib import sha256
from math import comb, floor, tau, pi
from pkgutil import get_data
from struct import iter_unpack
from zlib import decompress
from .metadata import MODELS

# Grid times in terrestrial days since J2000. The padded edges are never interpolated.
_FIRST = -16600
_RATE = 628.331965 / 36525
_PERIOD = 29.53058886
_N = 32
_WEIGHTS = tuple((-1)**i * comb(_N-1, i) for i in range(_N))


def _inverse(v, roots, stride=1):
    """Unnormalized inverse radix-2 FFT. The generator pre-divides by the length."""
    if len(v) == 1:
        return v
    even = _inverse(v[::2], roots, 2 * stride)
    odd = _inverse(v[1::2], roots, 2 * stride)
    for j, x in enumerate(odd):
        a, b = even[j], roots[j * stride] * x
        even[j], odd[j] = a + b, a - b
    return even + odd


@lru_cache(maxsize=2)
def _grid(name):
    scale, step, digest = MODELS[name]
    data = get_data(__package__, name + '.bin')
    if data is None or sha256(data).hexdigest() != digest:
        raise ValueError("Model data mismatch: " + name)
    planes = decompress(data)
    n = int(65536 / step)
    width = n + 2
    if len(planes) != 8 * width:
        raise ValueError("Invalid model length")
    packed = bytearray(len(planes))
    for j in range(8):
        packed[j::8] = planes[j*width:(j+1)*width]

    def signed(x):
        return ((x >> 1) ^ -(x & 1)) / scale

    coeff = [complex(signed(a), signed(b)) for a,b in iter_unpack('<QQ',packed)]
    coeff.extend(x.conjugate() for x in coeff[-2:0:-1])
    roots = [exp(1j*tau*j/n) for j in range(n//2)]
    return array('d',(x.real for x in _inverse(coeff, roots)))


def _residual(name, t):
    """Interpolate a phase residual in equivalent seconds of mean motion."""
    if not -10500 <= t <= 37300:
        raise ValueError("TT outside interpolable interval")
    table = _grid(name)
    u = (t - _FIRST) / MODELS[name][1]
    base = floor(u) + 1 - _N//2
    x = u - base
    if x == int(x):
        return table[base + int(x)]
    num = den = 0.
    for i, w in enumerate(_WEIGHTS):
        ratio = w / (x-i)
        num += ratio * table[base+i]
        den += ratio
    return num/den


def _root(name, mean, factor):
    # Secant steps in seconds relative to the mean crossing.
    x, g = 0., factor * _residual(name, mean)
    y = -g
    for _ in range(10):
        t = mean + y / 86400
        f = y + factor * _residual(name, t)
        if abs(f) < 5e-7:
            return t
        if f == g:
            break
        x, g, y = y, f, y - f * (y - x) / (f - g)
    raise ArithmeticError("Could not solve angular crossing")


def solar_tt(k):
    """Apparent solar longitude k * 15 degrees. TT day offset from J2000."""
    if type(k) is not int or not -653 <= k <= 2418:
        raise ValueError("Solar index outside 1972..2099")
    return _root('solar', (k * (pi/12) - 1.75347 - pi) / _RATE,
                 tau / (365.2422 * _RATE))


def moon_tt(k):
    """Zero Moon-Sun elongation. Lunation zero is January 2000."""
    if type(k) is not int or not -346 <= k <= 1236:
        raise ValueError("Lunation outside 1972..2099")
    return _root('moon', 5.26 + k * _PERIOD, 1.)
