"""Rebuild with verified inputs in a new scratch directory. No downloads or deployment."""

import hashlib, csv, sys, subprocess, shutil, os, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np

if not __debug__:
    raise RuntimeError("Run without -O")
here = Path(__file__).resolve().parent
root = here.parent
src = Path(sys.argv[1]).resolve()


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def run(script):
    subprocess.run(
        [sys.executable, "-Bu", "-X", "utf8", str(here / script)], cwd=tmp, check=True
    )


inputs = {
    "excerpt.bsp": "3adf207c1e5279b5679dbc4e0ba5aaf9574bec34ca3d97bee77b70a942c34b98",
    "full.bsp": "a70f596bd2e1390079a0f41ff74505052d124cef69a1dba6451f164c1b6fbc38",
    "de440.bsp": "a4ce9bf9b3282becc9f4b2ac3cebe03a2ae7599981aabd7265fd8482fff7c4b5",
    "de442s.bsp": "54d97562a5b094d298b1b8eafa5a2e17e3e010ce85e1a366d07f003ad159323c",
}
with TemporaryDirectory() as tmp:
    t = Path(tmp)
    for name, sha in inputs.items():
        assert digest(src / name) == sha, name
        shutil.copyfile(src / name, t / name)
    run("sample.py")
    run("build.py")
    for name, scale in [("solar", 1000000), ("moon", 1250000)]:
        h = digest(t / (name + str(scale) + ".bin"))
        print(name, h, flush=True)
        assert h == digest(root / "lunar_precision" / (name + ".bin"))
    with np.load(t / "check.npz") as a, np.load(root / "data" / "check.npz") as b:
        for k in ["t", "s", "m"]:
            assert np.max(np.abs(a[k] - b[k])) < 1e-6
    run("benchref.py")
    run("independent.py")
    for name in ["excerpt.csv", "ind-full.csv", "ind-de440.csv", "de442s.csv"]:

        def rows(path):
            with path.open(encoding="utf8") as f:
                return list(csv.DictReader(f))

        a, b = rows(t / name), rows(root / "data" / name)
        assert len(a) == len(b)
        assert all(x["kind"] == y["kind"] and x.get("k") == y.get("k") for x, y in zip(a, b))
        worst = max(
            abs(
                (
                    datetime.datetime.fromisoformat(x["utc8"])
                    - datetime.datetime.fromisoformat(y["utc8"])
                ).total_seconds()
            )
            for x, y in zip(a, b)
        )
        print("reference", name, len(a), worst, flush=True)
        assert worst <= 0.00001
    shutil.copyfile(root / "results" / "predicted.csv", t / "predicted.csv")
    run("cross.py")
