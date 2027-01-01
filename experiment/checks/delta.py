"""Historical USNO comparison. Each invocation reads the current temporary table."""

from datetime import datetime
from pathlib import Path
import math
from lunar_python.util import ShouXingUtil as S

values = []
for line in Path("deltat.data").read_text().splitlines():
    y, m, d, v = line.split()
    date = datetime(int(y), int(m), int(d))
    # Evaluate at the UT1 month boundary; the tabulated offset converts UT1 to TT.
    days = ((date - datetime(2000, 1, 1, 12)).total_seconds() + float(v)) / 86400
    values.append(S.dtT(days) * 86400 - float(v))
assert len(values) == 178
print(
    "USNO 2012-01 to 2026-10",
    len(values),
    "RMS s",
    math.sqrt(sum(v * v for v in values) / len(values)),
    "max absolute s",
    max(map(abs, values)),
)
print("2020 left sample and boundary", S.dtCalc(2020 - 1e-7), S.dtCalc(2020))
