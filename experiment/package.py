"""Build a reproducible, importable zipapp with only stdlib Python and angle coefficients."""

from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

folder = Path("lunar_precision")
with ZipFile("LunarPrecision.pyz", "w") as f:

    def add(name, body):
        info = ZipInfo(name, date_time=(2027, 1, 1, 0, 0, 0))
        info.external_attr = 0o644 << 16
        f.writestr(info, body, compress_type=ZIP_DEFLATED, compresslevel=9)

    add("__main__.py", b"from lunar_precision import __main__\n")
    for p in sorted(folder.iterdir()):
        if p.suffix in (".bin", ".py"):
            add(p.as_posix(), p.read_bytes())
