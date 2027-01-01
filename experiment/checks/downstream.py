"""Query real upstream public APIs at term transition endpoints, plus one day away.
Compare results only after running separate processes under each model.
"""

from profiles import *
import json
from collections import Counter

S = dt.timedelta(seconds=1)
DAY1 = dt.timedelta(days=1)
sample = {323, 570, 629, 1241}


def solar(d):
    return Solar.fromYmdHms(d.year, d.month, d.day, d.hour, d.minute, d.second)


def by_jd(t):
    return D(Solar.fromJulianDay(Solar.J2000 + t).toYmdHms())


def info(d, extra=False):
    l = solar(d).getLunar()
    basic = dict(
        prev=l.getPrevJieQi().getName(),
        nxt=l.getNextJieQi().getName(),
        name=l.getJieQi(),
        month=l.getMonthInGanZhi(),
        exact=l.getMonthInGanZhiExact(),
        year=l.getYearInGanZhiExact(),
        bazi=l.getBaZi(),
    )
    if extra:
        e = l.getEightChar()
        basic.update(
            yun1=e.getYun(1, 1).getStartSolar().toYmdHms(),
            yun2=e.getYun(1, 2).getStartSolar().toYmdHms(),
            dayprev=l.getPrevJieQi(True).getName(),
            hou=l.getHou(),
            wuhou=l.getWuHou(),
        )
    return basic


def away(d):
    l = solar(d).getLunar()
    e = l.getEightChar()
    # Select a gender for which the direction is forward so the upcoming term controls Yun.
    g = int(l.getYearGanIndexExact() % 2 == 0)
    y1 = e.getYun(g, 1)
    y2 = e.getYun(g, 2)
    assert y1.isForward() and y2.isForward()
    return [
        g,
        y1.getStartSolar().toYmdHms(),
        y2.getStartSolar().toYmdHms(),
        l.getNextJie().getName(),
        l.getBaZi(),
    ]


def collect(mode):
    install(mode)
    out = {}
    for r in terms:
        name = r["name"]
        k = int(r["k"])
        a, b = [by_jd(jd(D(r[method]))) for method in ("original", "de442")]
        t = min(a, b)
        u = max(a, b)
        # Confirm public API table independently of calculated test inputs.
        lookup = solar(t).getLunar().getJieQiTable()
        actual = D(lookup["DONG_ZHI" if name == "冬至" else name].toYmdHms())
        assert actual == (a if mode == "base" else b), (k, a, b, actual)
        if t == u:
            continue
        rec = dict(k=k, name=name, a=str(a), b=str(b), span=int((u - t).total_seconds()))
        for label, d in [("left", t - S), ("inside", t), ("last", u - S), ("right", u)]:
            rec[label] = info(d, label == "inside" and k in sample)
        if k % 2:
            rec["away"] = away(t - DAY1)
            if u.year <= 2026 and u.year >= 1972:
                pillars = rec["right"]["bazi"]
                rec["reverse"] = [
                    s.toYmdHms() for s in Solar.fromBaZi(*pillars, base_year=u.year)
                ]
        out[k] = rec
    with open(mode + ".json", "w") as f:
        json.dump(list(out.values()), f)


def compare():
    a = json.load(open("base.json"))
    b = json.load(open("full.json"))
    assert len(a) == len(b)
    groups = {"1972-2099": Counter(), "2012-2026": Counter(), "2026-2099": Counter()}
    examples = {}
    for x, y in zip(a, b):
        assert x["k"] == y["k"]
        k = x["k"]
        t = D(x["a"])
        u = D(x["b"])
        n = x["span"]
        cat = ["1972-2099"]
        if 2012 <= t.year <= 2026:
            cat.append("2012-2026")
        if 2026 <= t.year <= 2099:
            cat.append("2026-2099")

        def count(key, w=1):
            for group in cat:
                groups[group][key] += w

        count("changes")
        count("integer seconds", n)
        if t.replace(second=0) != u.replace(second=0):
            count("minute field changes")
        if t.replace(minute=0, second=0) != u.replace(minute=0, second=0):
            count("hour field changes")
        if t.date() != u.date():
            count("day changes")
        for key in ("prev", "nxt", "exact", "year", "bazi"):
            assert x["left"][key] == y["left"][key] and x["right"][key] == y["right"][key], (
                k,
                key,
                "out",
            )
            assert (x["inside"][key] != y["inside"][key]) == (
                x["last"][key] != y["last"][key]
            ), (k, key, "in")
            if x["inside"][key] != y["inside"][key]:
                count(key)
                count(key + " seconds", n)
        if x["inside"]["year"] != y["inside"]["year"]:
            examples.setdefault("year", []).append(
                (min(t, u), x["inside"]["bazi"], y["inside"]["bazi"])
            )
        if k % 2:
            assert x["away"][0] == y["away"][0] and x["away"][3:] == y["away"][3:]
            for idx in [1, 2]:
                if x["away"][idx] != y["away"][idx]:
                    count("day before yun" + str(idx))
                    examples.setdefault("yun" + str(idx), []).append(
                        (min(t, u) - DAY1, x["name"], x["away"], y["away"])
                    )
            if "reverse" in x:
                count("reverse probes")
                if x["reverse"] != y["reverse"]:
                    count("reverse changes")
                    examples.setdefault("reverse", []).append(
                        (x["name"], x["right"]["bazi"], x["reverse"], y["reverse"])
                    )
        if k in sample:
            print("Sample", k, x["name"], min(t, u), "inclusive to", max(t, u), "exclusive")
            for label, z in [("base", x), ("full", y)]:
                print(label, z["inside"])
        if t.date() != u.date():
            print("DATE", x, y)
    for key, v in groups.items():
        print("summary", key, dict(v))
    for key, arr in examples.items():
        print("examples", key, len(arr))
        for item in arr[-4:]:
            print(item)
    assert (
        groups["1972-2099"]["changes"]
        == groups["1972-2099"]["prev"]
        == groups["1972-2099"]["nxt"]
    )


if __name__ == "__main__":
    if sys.argv[1] == "compare":
        compare()
    else:
        collect(sys.argv[1])
