import csv, datetime as dt, statistics as st


def rnd(t, n):
    return (t + dt.timedelta(microseconds=n * 500000)).replace(
        microsecond=0, **({"second": 0} if n == 60 else {})
    )


def count(a, b, n):
    return sum(rnd(x, n) == rnd(y, n) for x, y in zip(a, b))


with open("methods.csv", "w", newline="") as f, open("exceptions.csv", "w", newline="") as g:
    w = csv.writer(f)
    w.writerow(
        "kind start end method N MAE max sec_matches minute_matches day_matches worse new_minute_misses".split()
    )
    z = csv.writer(g)
    z.writerow("event ref original proposed old_error_s new_error_s".split())
    for kind in ["term", "moon"]:
        rows = list(csv.DictReader(open(kind + ".csv")))
        for p, q in [
            (1972, 2011),
            (2012, 2026),
            (2026, 2099),
            (2026, 2026),
            (2027, 2099),
            (1972, 2099),
        ]:
            a = [r for r in rows if p <= int(r["ref"][:4]) <= q]

            def ts(m):
                return [dt.datetime.fromisoformat(r[m]) for r in a]

            ref = ts("ref")
            old = ts("original")
            for k in ["original", "sync", "time_only"] + ["de442", "de440"]:
                t = ts(k)
                err = [abs((x - y).total_seconds()) for x, y in zip(t, ref)]
                worse = [
                    i
                    for i, (e, r, o) in enumerate(zip(err, ref, old))
                    if e > abs((o - r).total_seconds())
                ]
                miss = [
                    i
                    for i, (x, r, o) in enumerate(zip(t, ref, old))
                    if rnd(o, 60) == rnd(r, 60) != rnd(x, 60)
                ]
                row = [
                    kind,
                    p,
                    q,
                    k,
                    len(t),
                    round(st.mean(err), 6),
                    max(err),
                    count(t, ref, 1),
                    count(t, ref, 60),
                    sum(x.date() == r.date() for x, r in zip(t, ref)),
                    len(worse),
                    len(miss),
                ]
                w.writerow(row)
                if (
                    kind == "term"
                    and p in (1972, 2012, 2026)
                    and p != q
                    or kind == "moon"
                    and k == "de442"
                    and p != q
                ):
                    print(*row)
                if p == 1972 and q == 2099 and k == "de442":
                    for i in range(len(t)):
                        if i in worse or rnd(t[i], 60) != rnd(ref[i], 60):
                            z.writerow(
                                [
                                    a[i]["name"],
                                    ref[i],
                                    old[i],
                                    t[i],
                                    abs((ref[i] - old[i]).total_seconds()),
                                    err[i],
                                ]
                            )
