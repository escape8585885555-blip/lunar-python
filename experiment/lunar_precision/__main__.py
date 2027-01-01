import argparse
from . import events
p = argparse.ArgumentParser(description="Solar terms and new moons, UTC+08 (1972..2099)")
p.add_argument("year", type=int)
a = p.parse_args()
for e in events(a.year):
    print(e.name, e.beijing.isoformat(timespec='microseconds'),
          e.rounded("second").strftime("%Y-%m-%d %H:%M:%S"),
          e.rounded("minute").strftime("%Y-%m-%d %H:%M"))
