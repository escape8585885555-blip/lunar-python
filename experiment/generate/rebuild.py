"""Run in a disposable directory. Use the two original JPL files; no network."""

from pathlib import Path
from tempfile import TemporaryDirectory
import sys, shutil, subprocess, os, csv, hashlib, datetime as dt

here = Path(__file__).resolve().parent
experiment = here.parent
repo = experiment.parent
source = Path(sys.argv[1]).resolve()
if not __debug__:
    raise RuntimeError("Run without -O")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(*args):
    subprocess.run([sys.executable, "-B", "-X", "utf8", *args], check=True)


with TemporaryDirectory() as td:
    out = Path(td)
    for name, expected in [
        ("de440s.bsp", "c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2"),
        ("de442s.bsp", "54d97562a5b094d298b1b8eafa5a2e17e3e010ce85e1a366d07f003ad159323c"),
    ]:
        assert sha(source / name) == expected, name
        shutil.copyfile(source / name, out / name)
    for f in ("make.py", "astro.py", "reference.py", "compute.py"):
        shutil.copyfile(here / f, out / f)
    shutil.copyfile(experiment / "data/tai.dat", out / "tai.dat")
    os.chdir(out)
    try:
        run("make.py")
        for name in ["solar", "moon"]:
            actual = sha(out / (name + "7.bin"))
            print(name, "reconstructed SHA-256", actual, flush=True)
            assert actual == sha(experiment / "lunar_precision" / (name + ".bin"))
        run("reference.py")
        shutil.copytree(repo / "lunar_python", out / "lunar_python")
        run("compute.py", "orig")
        run(str(experiment / "checks" / "sync.py"))
        run("compute.py", "fixed")
        for kind in ["term", "moon"]:
            rows = lambda p: list(csv.DictReader(p.open(encoding="utf8")))
            result, saved = (
                rows(out / (kind + ".csv")),
                rows(experiment / "data" / (kind + ".csv")),
            )
            assert len(result) == len(saved)
            for a, b in zip(result, saved):
                assert (a["k"], a["name"]) == (b["k"], b["name"])
                for key in ("ref", "original", "sync", "de442", "time_only", "de440"):
                    t, u = [dt.datetime.fromisoformat(x[key]) for x in [a, b]]
                    assert abs((t - u).total_seconds()) <= 0.000005, (kind, a["k"], key, t, u)
            print("rechecked", kind, len(result), flush=True)
    finally:
        os.chdir(here)
