"""Date and time semantics under the same four isolated upstream profiles."""

from downstream import *


def noon(d):
    return D(d + " 12:00:00")


def stamp_obj(o):
    return o.getSolar().toYmdHms() if o else None


def get(mode):
    install(mode)
    result = {}
    for start, count in [("2084-03-17", 21), ("2097-08-06", 32)]:
        for j in range(count):
            day = noon(start) + j * DAY1
            l = solar(day).getLunar()
            result[str(day.date())] = dict(
                ymd=(l.getMonth(), l.getDay()),
                name=l.getJieQi(),
                hou=l.getHou(),
                wuhou=l.getWuHou(),
                bazi=l.getBaZi(),
                festival=l.getFestivals(),
                other=l.getOtherFestivals(),
            )
    for date in ("2012-09-07", "2022-12-22", "2025-06-05", "2050-12-07"):
        l = solar(noon(date)).getLunar()
        print(
            mode,
            date,
            "getCurrentJieQi",
            stamp_obj(l.getCurrentJieQi()),
            "getCurrentJie",
            stamp_obj(l.getCurrentJie()),
            "getCurrentQi",
            stamp_obj(l.getCurrentQi()),
        )
    d = D("2026-04-04 02:39:59")
    print(mode, "day-before", d, "gender,sect1,sect2,jie,pillars", away(d))
    for date in ("2084-03-19", "2084-03-20"):
        l = solar(noon(date)).getLunar()
        julian = jd(noon(date))
        print(
            mode,
            date,
            "calcQi",
            datetime_of(U.calcQi(julian)).date(),
            "getJieQi",
            l.getJieQi(),
            "getCurrentQi",
            stamp_obj(l.getCurrentQi()),
        )
    with open(mode + ".json", "w") as f:
        json.dump(result, f)


def compare_days():
    base = json.load(open("base.json"))
    full = json.load(open("full.json"))
    counter = Counter()
    for key, a in base.items():
        b = full[key]
        changed = {k: (a[k], b[k]) for k in a if a[k] != b[k]}
        if changed:
            print(key, changed)
            counter.update(changed.keys())
    print("calendars", len(base), dict(counter))


if __name__ == "__main__":
    if sys.argv[1] == "compare":
        compare_days()
    else:
        get(sys.argv[1])
