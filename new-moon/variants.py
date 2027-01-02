"""Generate the variants in memory. No writes to the checkout."""
from pathlib import Path
import hashlib
import re
from types import ModuleType

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FILE = Path('lunar_python/util/ShouXingUtil.py')
RESULTS = HERE / 'results'
BASE = (ROOT/FILE).read_text(encoding='utf8')
assert hashlib.sha256(BASE.encode()).hexdigest() == '5247110bf663bce23e9185cc9d4022950a9f7be5664a619286c1b657476ad9d6'
PACKED_SHA = 'f75bde60ace4f7667254976df11c22fd423b8278dba308c3f3250e8ebc5fbddd'
LAST = 'ShouXingUtil.msaLon(t, -1, 60)'
FULL = 'ShouXingUtil.msaLon(t, -1, -1)'


def patched(filename):
    """Read this study's single-file unified diff, matching every context line."""
    lines = (HERE/filename).read_text(encoding='utf8').splitlines(keepends=True)
    src = BASE.splitlines(keepends=True)
    output, pos, j = [], 0, 2
    while j < len(lines):
        start, length, dst, count = map(int, re.match(
            r'@@ -(\d+),(\d+) \+(\d+),(\d+) @@', lines[j]).groups())
        assert start-1 >= pos
        output.extend(src[pos:start-1])
        pos = start-1
        j += 1
        while j < len(lines) and not lines[j].startswith('@@'):
            marker, line = lines[j][0], lines[j][1:]
            assert marker in ' +-'
            if marker != '+':
                assert src[pos] == line
                pos += 1
            if marker != '-':
                output.append(line)
            j += 1
        assert pos == start-1+length and len(output) == dst-1+count
    return ''.join(output + src[pos:])


def source(mode):
    if mode == 'original':
        return BASE
    if mode == 'one_line':
        return BASE.replace(LAST, FULL)
    if mode == 'stream':
        return patched('stream.patch')
    if mode == 'packed':
        return patched('full.patch')
    if mode == 'extra':
        # Offline control only. The extra terms are never part of the two patches.
        text = patched('full.patch')
        decl = '''from pathlib import Path
from struct import iter_unpack
from math import pi

_extra_terms = tuple((a/1e6, p/1e4, f/5e4, q/1e7) for a,p,f,q in
               iter_unpack('<HHIh', Path(__file__).with_name('extra.bin').read_bytes()))


def correction(t):
    v = 0.
    for a, p, f, q in _extra_terms:
        v += a * sin(p + t * (f + t * q))
    return v * (pi / 648000)


'''
        text = text.replace('class ShouXingUtil:', decl+'class ShouXingUtil:')
        old = '        t += (w - '+FULL+') / v'
        assert text.count(old) == 1
        return text.replace(old, '''        v = ShouXingUtil.mv(t) - ShouXingUtil.ev(t)
        t += (w - (ShouXingUtil.msaLon(t, -1, -1) + correction(t))) / v''')
    raise ValueError(mode)


def load(mode, extra=None):
    module = ModuleType('study')
    if mode == 'extra':
        assert extra and hashlib.sha256(extra.read_bytes()).hexdigest() == PACKED_SHA
        module.__file__ = str(extra.with_name('study.py'))
    exec(compile(source(mode), str(FILE), 'exec'), module.__dict__)
    return module.ShouXingUtil
