import statistics
from lunar_precision.angles import _residual

for kind in ["solar", "moon"]:
    errors = []
    for line in open(kind + ".check"):
        t, expected = map(float, line.split())
        errors.append(abs(_residual(kind, t) - expected) * 1e6)
    assert len(errors) == 4096
    print(
        kind,
        len(errors),
        "off-grid equivalent microseconds",
        statistics.mean(errors),
        max(errors),
    )
