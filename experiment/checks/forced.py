"""Negative control, only inside a fresh container. Never part of the runtime."""

import math, datetime, unittest, sys
from lunar_precision import events
from lunar_python.util import ShouXingUtil as U

epoch = datetime.datetime(2000, 1, 1, 12)
values = {True: {}, False: {}}
for y in range(1972, 2100):
    for e in events(y):
        values[e.name == "朔"][e.index] = (
            e.beijing.replace(tzinfo=None) - epoch
        ).total_seconds() / 86400


def wrap(name, moon):
    orig = getattr(U, name)
    step = math.tau if moon else math.pi / 12

    def use(w):
        k = round(w / step)
        if abs(w - step * k) < 1e-9 and k in values[moon]:
            return values[moon][k]
        return orig(w)

    setattr(U, name, staticmethod(use))


for name in ["shuoHigh", "qiHigh", "qiAccurate"]:
    wrap(name, name == "shuoHigh")
r = unittest.TextTestRunner().run(
    unittest.defaultTestLoader.discover("test", pattern="*Test.py")
)
print(r.testsRun, len(r.failures), len(r.errors), len(r.skipped))
sys.exit(0 if r.wasSuccessful() else 1)
