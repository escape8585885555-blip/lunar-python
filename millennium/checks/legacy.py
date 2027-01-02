"""Check all original tests directly, neither patching nor replacing any old method."""

import sys, unittest, csv, datetime as dt
import lunar_python
from lunar_python import LunarYear, Solar, Lunar
from lunar_python.util import ShouXingUtil as U
from concurrent.futures import ThreadPoolExecutor


def old(y):
    base = LunarYear.fromYear(y)
    return tuple(base.getJieQiJulianDays()), tuple(
        (x.getFirstJulianDay(), x.getMonth(), x.getDayCount()) for x in base.getMonthsInYear()
    )


years = range(2027, 3028)
prior = {y: old(y) for y in years}
methods = [U.qiAccurate, U.calcQi, U.calcShuo, U.dtT, U.qiHigh, U.shuoHigh]
sys.path.insert(0, "Millennium.pyz")
import lunar_precision as p

p.events(2027)
with ThreadPoolExecutor(max_workers=4) as pool:
    results = list(pool.map(p.events, list(years) * 2))
assert len(results) == 2 * len(years) and results[: len(years)] == results[len(years) :]
assert all(old(y) == prior[y] for y in years)
assert methods == [U.qiAccurate, U.calcQi, U.calcShuo, U.dtT, U.qiHigh, U.shuoHigh]
print(
    "1001 years, repeated concurrent new calls, exact legacy JD, month numbers, starts and lengths unchanged"
)
test = unittest.defaultTestLoader.discover("test", pattern="*Test.py")
result = unittest.TextTestRunner().run(test)
assert not result.skipped and result.wasSuccessful() and result.testsRun == int(sys.argv[1])
