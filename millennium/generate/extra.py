import subprocess, struct, concurrent.futures, time, sys
from pathlib import Path

url = "https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de441_part-2.bsp"


def fetch(a, b):
    p = Path("chunks") / ("%d-%d" % (a, b))
    if p.exists() and p.stat().st_size == b - a:
        return p.read_bytes()
    for j in range(7):
        try:
            v = subprocess.check_output(
                ["curl", "-fsSL", "--max-time", "90", "-r", f"{a}-{b - 1}", url]
            )
            assert len(v) == b - a, len(v)
            p.write_bytes(v)
            return v
        except Exception as e:
            print("retry", a, str(e)[:70], flush=True)
            time.sleep(j + 1)
    raise RuntimeError(a)


if not __debug__:
    raise RuntimeError("Use without -O")
if sys.argv[1:] not in (["full"], ["excerpt"]):
    raise SystemExit("Choose full or excerpt")
full = sys.argv[1] == "full"
Path("chunks").mkdir(exist_ok=True)
h = fetch(0, 64512)
o = 62464
chunks = []
for i in range(int(struct.unpack_from("<d", h, o + 16)[0])):
    a, b, k, c, f, t, l, r = struct.unpack_from("<dd6i", h, o + 24 + i * 40)
    print(i, a / 86400, b / 86400, k, c, f, t, l, r)
    if k in ((3, 5, 6, 10, 301, 399) if full else (3, 10, 301, 399)):
        chunks.append((k, l, r))


def info(x):
    k, l, r = x
    d, period, size, n = struct.unpack("<4d", fetch(r * 8 - 32, r * 8))
    print(k, d / 86400, period / 86400, size, n, flush=True)
    return (d, period, int(size), int(n))


with concurrent.futures.ThreadPoolExecutor(4) as pool:
    for x, table in zip(chunks, pool.map(info, chunks)):
        print(x, table)
import math, hashlib


def excerpt(x):
    k, l, r = x
    init, step, size, n = info(x)
    lo = math.floor((-11000 * 86400 - init) / step)
    hi = math.ceil((395000 * 86400 - init) / step)
    assert 0 <= lo < hi <= n
    a = (l - 1 + lo * size) * 8
    b = (l - 1 + hi * size) * 8
    parts = [(p, min(b, p + 4194304)) for p in range(a, b, 4194304)]
    data = b"".join(pool.map(lambda ab: fetch(*ab), parts))
    assert abs(struct.unpack_from("<d", data, 0)[0] - (init + (lo + 0.5) * step)) < 1
    assert (
        abs(
            struct.unpack_from("<d", data, len(data) - size * 8)[0] - (init + (hi - 0.5) * step)
        )
        < 1
    )
    return (
        k,
        init + lo * step,
        init + hi * step,
        data + struct.pack("<4d", init + lo * step, step, size, hi - lo),
    )


out = bytearray(h)
struct.pack_into("<d", out, o + 16, len(chunks))
with concurrent.futures.ThreadPoolExecutor(5) as pool:
    for i, x in enumerate(chunks):
        k, start, end, data = excerpt(x)
        addr = len(out) // 8 + 1
        out.extend(data)
        struct.pack_into(
            "<dd6i",
            out,
            o + 24 + i * 40,
            start,
            end,
            k,
            3 if k > 10 else 0,
            1,
            2,
            addr,
            len(out) // 8,
        )
        out[o + 1024 + i * 40 : o + 1024 + (i + 1) * 40] = f"DE441 EXCERPT {k}".encode().ljust(
            40
        )
        print("done", k, len(out), flush=True)
struct.pack_into("<i", out, 84, len(out) // 8 + 1)
out.extend(b"\0" * (-len(out) % 1024))
print(hashlib.sha256(out).hexdigest())
expected = (
    "a70f596bd2e1390079a0f41ff74505052d124cef69a1dba6451f164c1b6fbc38"
    if full
    else "3adf207c1e5279b5679dbc4e0ba5aaf9574bec34ca3d97bee77b70a942c34b98"
)
assert hashlib.sha256(out).hexdigest() == expected
Path(sys.argv[1] + ".bsp").write_bytes(out)
