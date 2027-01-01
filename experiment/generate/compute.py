from astro import *
from lunar_python.util import ShouXingUtil as U
import csv, datetime as dt, sys

epoch = dt.datetime(2000, 1, 1, 12)


def stamp(t):
    return epoch + dt.timedelta(days=float(t))


leaps = [
    (float(q.split("=JD")[1].split()[0]) - j0, float(q.split("TAI-UTC=")[1].split()[0]))
    for q in open("tai.dat")
    if int(q.split()[0]) >= 1972
]


def bj(t):
    d = stamp(t)
    day, n = next((day, n) for day, n in reversed(leaps) if t >= day + (32.184 + n) / 86400)
    civil = d + dt.timedelta(seconds=28800 - 32.184 - n)
    utc = civil - dt.timedelta(hours=8)
    assert erfa.dat(utc.year, utc.month, utc.day, 0.0) == n
    return civil


def cols(moon):
    K = np.arange(-360, 1250) if moon else np.arange(-680, 2420)
    w = K * (2 * pi if moon else pi / 12)
    T = np.array([(U.msaLonT if moon else U.saLonT)(float(x)) * 36525 for x in w])
    keep = np.array([1972 <= stamp(t + 1 / 3).year <= 2099 for t in T])
    return K[keep], T[keep]


for moon in (False, True):
    k, T = cols(moon)
    file = "moon" if moon else "term"
    original = [stamp(t + 1 / 3 - U.dtT(t)) for t in T]
    if sys.argv[1] == "orig":
        np.save(
            file + ".npy", np.array([d.isoformat(timespec="microseconds") for d in original])
        )
        continue
    import warnings

    warnings.filterwarnings("ignore", message="ERFA function.*dubious year.*")
    before = np.load(file + ".npy")
    refs = [r for r in csv.DictReader(open("events.csv")) if r["kind"] == file]
    assert len(T) == len(refs)
    C = roots(k, SPK.open("de442s.bsp"), moon)
    D = roots(k, SPK.open("de440s.bsp"), moon)
    with open(file + ".csv", "w") as out:
        wr = csv.writer(out)
        wr.writerow(["name", "k", "ref", "original", "sync", "time_only", "de442", "de440"])
        for row, i, t, x, y, c, e in zip(refs, k, T, before, original, C, D):
            tt = dt.datetime.fromisoformat(row["tt"])
            assert abs((stamp(t) - tt).total_seconds()) < 30
            ref = bj((tt - epoch).total_seconds() / 86400)
            assert (
                abs((ref - dt.datetime.fromisoformat(row["utc8_69_184"])).total_seconds())
                <= 0.000002
                if tt.year >= 2018
                else True
            )
            wr.writerow([row["name"], i, ref, x, y, bj(t), bj(c), bj(e)])
    print(file, len(T))
