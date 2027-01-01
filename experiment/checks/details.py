"""Numerical decomposition of each failing assertion and rounding thresholds."""

from profiles import *

samples = {
    323: ("test7", 2012, 9, "白露"),
    570: ("test2", 2023, 6, "冬至"),
    629: ("test3", 2025, 6, "芒种"),
    1241: ("test8", 2050, 12, "DA_XUE"),
}


def stamp(t):
    return datetime_of(t).isoformat(timespec="microseconds", sep=" ")


def display(t):
    return Solar.fromJulianDay(t + Solar.J2000).toYmdHms()


def direct_min(t):
    return (datetime_of(t) + dt.timedelta(seconds=30)).strftime("%Y-%m-%d %H:%M")


def sec(t):
    return f"{t * DAY:+.6f}"


def rounded_sec(t):
    return D(display(t))


carry = [0, 0]
changed_refine = 0
max_quant = 0
for r in terms:
    k = int(r["k"])
    w = k * step
    tt = U.saLonT(w) * 36525
    t0 = old_clock(tt)
    t1 = event(r, "clock")
    t2 = event(r, "model")
    t3 = event(r, "full")
    tr = event(r, "refine")
    ref = jd(D(r["ref"]))
    assert abs(t0 - jd(D(r["original"]))) * DAY < 2e-6
    assert abs(t1 - jd(D(r["time_only"]))) * DAY < 2e-6
    assert abs(t0 - U.qiAccurate(w)) * DAY < 2e-6
    changed_refine += display(t0) != display(tr)
    for idx, t in enumerate((t0, t3)):
        raw = datetime_of(t)
        if raw.second == 59 and raw.microsecond >= 500000:
            assert rounded_sec(t) == (raw + dt.timedelta(seconds=1)).replace(microsecond=0)
            carry[idx] += 1
    if k not in samples:
        continue
    test, y, m, key = samples[k]
    l = Lunar.fromYmd(y, m, 1)
    anchor = l.getSolar().getYear()
    index = Lunar.JIE_QI_IN_USE.index(key)
    jd0 = LunarYear.fromYear(anchor).getJieQiJulianDays()[index]
    assert display(t0) == l.getJieQiTable()[key].toYmdHms()
    assert abs(t0 - (jd0 - Solar.J2000)) * DAY < 0.00004
    print(
        test,
        "k",
        k,
        "angle",
        k * 15 % 360,
        "event",
        r["name"],
        "query lunar",
        y,
        m,
        1,
        "solar",
        l.getSolar().toYmd(),
        "anchor",
        anchor,
        "key",
        key,
        "slot",
        index,
    )
    print(
        "TT old",
        stamp(tt),
        "TT model",
        stamp(tt_from_civil(t3)),
        "ΔT old(s)",
        sec(U.dtT(tt)),
        "TT-UTC(s)",
        sec(tt + 1 / 3 - t1),
    )
    for label, t in [
        ("base", t0),
        ("sync", jd(D(r["sync"]))),
        ("refine", tr),
        ("clock", t1),
        ("model", t2),
        ("full", t3),
        ("ref", ref),
    ]:
        print(
            f"{label:7s}",
            stamp(t),
            "JD→sec",
            display(t),
            "raw→min",
            direct_min(t),
            "shift",
            sec(t - t0),
            "vs_ref",
            sec(t - ref),
        )
    print(
        "delta_clock_s",
        sec(t1 - t0),
        "delta_root_s",
        sec(t3 - t1),
        "sum_s",
        sec(t3 - t0),
        "JD_loss_s",
        sec((jd0 - Solar.J2000) - t0),
        "sec_threshold_margin_s",
        sec((0.5 - abs((t3 - jd(rounded_sec(t3))) * DAY)) / DAY),
    )
    print(
        "legacy sec window to ref lower bound (s)",
        f"{max(0.0, abs((ref - jd(rounded_sec(t0))) * DAY) - 0.5):.6f}",
    )
    print(
        "all rounded minutes agree",
        len(set(direct_min(t) for t in (t0, t1, t2, t3, tr, ref))) == 1,
    )
print(
    "1972-2099 carry 59.5+ verified for old/full",
    carry,
    "refining old model changes this many second displays",
    changed_refine,
)
