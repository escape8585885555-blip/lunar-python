import argparse
from . import events

p = argparse.ArgumentParser(description="Solar terms and new moons, UTC+08 (2027..3027)")
p.add_argument("year", type=int)
a = p.parse_args()
print(
    "Scenario only: TT minus UTC held at 69.184 s. Columns: event, UTC+08, rounded second, rounded minute."
)
for e in events(a.year):
    print(
        e.name,
        e.beijing.isoformat(timespec="microseconds"),
        e.rounded("second").strftime("%Y-%m-%d %H:%M:%S"),
        e.rounded("minute").strftime("%Y-%m-%d %H:%M"),
    )
