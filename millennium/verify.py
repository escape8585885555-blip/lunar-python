"""Offline standard-library verification. Uses a temporary directory, no file downloads."""

import argparse
import csv
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("Run with assertions enabled")
parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, help="Save a new directory of verification results")
args = parser.parse_args()
if args.output:
    args.output.mkdir(parents=True, exist_ok=False)


def report(name, bs):
    if args.output:
        (args.output / name).write_bytes(bs)


def run(file, *params):
    job = subprocess.run(
        [sys.executable, "-BSu", "-X", "utf8", file, *params],
        cwd=d,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    print(job.stdout.decode("utf8"))
    report(Path(file).stem + ".txt", job.stdout)
    job.check_returncode()


def tests():
    return {
        p.relative_to(d): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (d / "test").rglob("*.py")
    }


with TemporaryDirectory() as path:
    d = Path(path)
    shutil.copytree(HERE / "lunar_precision", d / "lunar_precision")
    shutil.copyfile(HERE / "package.py", d / "package.py")
    run("package.py")
    archive = d / "Millennium.pyz"
    print("Runtime bytes:", archive.stat().st_size)
    assert archive.stat().st_size < 200 * 1024
    shutil.rmtree(d / "lunar_precision")
    for f in (HERE / "checks").glob("*.py"):
        shutil.copyfile(f, d / f.name)
    for f in (HERE / "data").iterdir():
        if f.is_file():
            shutil.copyfile(f, d / f.name)
    run("verify.py")
    for file in ("predicted.csv", "exceptions.csv", "summary.csv"):
        raw = (d / file).read_bytes().replace(b"\r\n", b"\n")
        report(file, raw)
        if file == "summary.csv":
            rows = list(csv.DictReader(raw.decode().splitlines()))
            main = [
                r
                for r in rows
                if r["comparison"] == "DE441-ERFA"
                and r["start"] == "2028"
                and r["end"] == "3027"
            ]
            assert len(main) == 2 and sum(int(x["count"]) for x in main) == 36368
            assert all(
                float(x["max_abs_ms"]) < 1
                and int(x["different_minutes"]) == int(x["different_days"]) == 0
                for x in main
            )
    print("Cross-check: timestamps and exceptional rows are recomputed from the package.")
    for folder in ("test", "lunar_python"):
        shutil.copytree(HERE.parent / folder, d / folder)
    before = tests()
    assert (
        before[Path("test/JieQiTest.py")]
        == "f553da9ac2033ce08c8b7d6c21ee966d9c3fa49f635b3e5e84ed88a9758c4a18"
    )
    run("legacy.py", "248")
    assert tests() == before
    print(
        "PASS: upstream tests unchanged, no network or third-party runtime packages required."
    )
