"""Apply the coefficient hunk only to a disposable checkout (no Git required)."""

from pathlib import Path


def apply(root):
    source = root / "lunar_python/util/ShouXingUtil.py"
    lines = (Path(__file__).parent / "delta.patch").read_text(encoding="utf8").splitlines()
    hunk = lines[
        5 : next(i for i, x in enumerate(lines) if i > 1 and x.startswith("diff --git"))
    ]
    original = source.read_text(encoding="utf8")

    def block(s):
        return "\n".join(x[1:] for x in hunk if x[:1] in [" ", s])

    before, after = block("-"), block("+")
    assert before and original.count(before) == 1
    source.write_text(original.replace(before, after), encoding="utf8")


if __name__ == "__main__":
    if not Path("events.csv").exists():
        raise RuntimeError("Use generate/rebuild.py")
    if Path.cwd().resolve() == Path(__file__).resolve().parents[2]:
        raise RuntimeError("Refusing to edit the checkout")
    apply(Path.cwd())
