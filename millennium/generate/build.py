from pathlib import Path
import numpy as np, math, bz2

grid = np.load("grid.npz")

for name, step, period in [("solar", 1.0, 365.2422), ("moon", 0.5, 29.53058886)]:
    # Nothing related to event times is used to generate the model.
    t = grid["t"][:: int(2 * step)]
    v = grid[name[0]][:: int(2 * step)]
    s = (np.minimum(t - t[0], t[-1] - t) / 13500).clip(0.0, 1.0)
    w = np.sin(s * np.pi / 2) ** 2
    w = w**4 * (1 + (1 - w) * (4 + (1 - w) * (10 + (1 - w) * 20)))
    f = np.fft.rfft(w * v) / len(v)
    assert len(v) == int(393216 / step)

    def pack(scale):
        A = np.rint(np.stack((f.real, f.imag), axis=1) * scale).astype("<i8")
        b = A.copy()
        for j in range(2):
            b[1:] = np.diff(b, axis=0)
        assert np.array_equal(np.cumsum(np.cumsum(b, axis=0), axis=0), A)
        u = (np.abs(b) * 2 - (b < 0)).astype("<i8")
        raw = u.view("u1").reshape(-1, 8).T.tobytes()
        blob = bz2.compress(raw)
        Path(name + str(scale) + ".bin").write_bytes(blob)
        print(name, scale, len(blob), flush=True)

    pack(1000000 if name == "solar" else 1250000)
