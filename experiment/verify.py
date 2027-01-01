"""Reproduce locally. Only temporary copies are changed. Run from a checkout."""

import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("Tests require Python assertions. Do not use -O.")
parser = argparse.ArgumentParser()
parser.add_argument(
    "--full",
    action="store_true",
    help="Add upstream tests, negative controls, downstream checks and parameter comparison.",
)
parser.add_argument("--output", type=Path, help="Export a new directory of local results.")
args = parser.parse_args()
if args.output:
    args.output.mkdir(parents=True, exist_ok=False)


def save(name, data):
    if args.output:
        (args.output / name).write_bytes(data)


def run(name, *cmd, failures=None, show=False):
    proc = subprocess.run(
        [sys.executable, "-B", "-S", "-X", "utf8", "-u", *cmd],
        cwd=work,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    out = proc.stdout.decode("utf8").replace("\r\n", "\n")
    save(name + ".txt", out.encode("utf8"))
    print(name, "exit", proc.returncode, flush=True)
    if show or proc.returncode != (1 if failures else 0):
        print(out)
    if failures:
        assert proc.returncode == 1 and "Ran 248 tests" in out
        assert f"FAILED (failures={len(failures)})" in out
        assert all(f"FAIL: {t} (JieQiTest.JieQiTest.{t})" in out for t in failures)
        print("Expected incompatibilities:", *failures)
    else:
        proc.check_returncode()
    return out


def hashes():
    return {
        p.relative_to(work): hashlib.sha256(p.read_bytes()).hexdigest()
        for d in ["test", "lunar_python"]
        for p in (work / d).rglob("*.py")
    }


with TemporaryDirectory(prefix="lunar-repro-") as temp:
    work = Path(temp)
    shutil.copytree(HERE / "lunar_precision", work / "lunar_precision")
    for src in (HERE / "checks").glob("*.py"):
        shutil.copy(src, work)
    run("standalone", "assess.py")
    plain = (work / "computed.csv").read_bytes()
    for f in (HERE / "data").iterdir():
        if f.is_file():
            shutil.copy(f, work)
    run("assessment", "assess.py", show=True)
    assert plain == (work / "computed.csv").read_bytes()
    run("offgrid", "offgrid.py", show=True)
    run("methods", "methods.py")
    run("rounding", "rounding.py")
    shutil.copy(HERE / "package.py", work)
    run("package", "package.py")
    print("zipapp bytes", (work / "LunarPrecision.pyz").stat().st_size)
    run("release", "release.py", show=True)
    for name in ["computed.csv", "summary.csv", "comparison.csv", "methods.csv"]:
        save(name, (work / name).read_bytes().replace(b"\r\n", b"\n"))
    if args.full:
        for directory in ("test", "lunar_python"):
            shutil.copytree(HERE.parent / directory, work / directory)
        initial = hashes()
        assert (
            initial[Path("test/JieQiTest.py")]
            == "f553da9ac2033ce08c8b7d6c21ee966d9c3fa49f635b3e5e84ed88a9758c4a18"
        )
        run("legacy", "legacy.py", "248", show=True)
        four = ["test2", "test3", "test7", "test8"]
        run("forced", "forced.py", failures=four)
        for mode in ["base", "moon", "days", "refine", "clock", "model", "accurate", "full"]:
            fail = (
                ["test8"]
                if mode == "clock"
                else four
                if mode in ("model", "accurate", "full")
                else None
            )
            run("profile-" + mode, "profiles.py", mode, failures=fail)
        run("details", "details.py")
        for script, modes in [
            ("downstream", ["base", "full", "compare"]),
            ("calendar_probe", ["base", "days", "accurate", "full", "compare"]),
        ]:
            for mode in modes:
                run(script + "-" + mode, script + ".py", mode)
        run("calendar", "calendar_comparison.py", show=True)
        assert initial == hashes(), "An upstream file changed"
        run("delta-original", "delta.py", show=True)
        sys.path.insert(0, str(HERE / "checks"))
        from sync import apply

        apply(work)
        run("delta-synced", "delta.py", show=True)
        print(
            "The final two runs below use a temporary copy with only the upstream default coefficients changed."
        )
        run("calendar-synced", "calendar_comparison.py", show=True)
        run("legacy-synced", "legacy.py", "248", show=True)
        final = hashes()
        assert [str(k).replace(chr(92), "/") for k, v in initial.items() if final[k] != v] == [
            "lunar_python/util/ShouXingUtil.py"
        ]
print(
    "Checks reproduced. See the forced profile for the four retained failures."
    if args.full
    else "Standalone checks reproduced."
)
