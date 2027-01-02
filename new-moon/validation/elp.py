"""Optional offline input preparation. No original ELP tables are bundled."""
import hashlib
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lunar_python.util import ShouXingUtil as S

ARC = math.pi / 648000
INPUT = {
    'elp_main.long': 'cb25f75d0badad62a3193e3dd52c508ff7d148fba3f3d4b9cdd8ea0b7d9957cb',
    'elp_pert.longT0': 'a7e947c5ebc4062d52fd00a8de8df50449cc916a4e854ed2f5d95c3afe01fbc2',
}
PACKED = 'f75bde60ace4f7667254976df11c22fd423b8278dba308c3f3250e8ebc5fbddd'

# D, F, l, l', Me, Ve, EMB, Ma, Ju, Sa, Ur, Ne, zeta in arcsec.
# Delaunay angles use the quadratic part of the IERS arguments.
# For the planetary arguments see the referenced ElpMpp02.cpp, lines 296-328.
INITIAL = [1072260.70369,335779.526232,485868.249036,1287104.79305,
           -108*3600+15*60+3.216919,-179*3600+58*60+44.758419,
           100*3600+27*60+59.13885,-5*3600+26*60+3.642778,
           34*3600+21*60+5.379392,50*3600+4*60+38.902495,
           -46*3600+3*60+4.354234,-56*3600+20*60+56.808371,
           -142*3600+18*60+59.95571]
RATE = [1602961601.2090,1739527262.8478,1717915923.2178,129596581.0481,
        538101628.66888,210664136.45777,129597742.293,68905077.65936,
        10925660.57335,4399609.33632,1542482.57845,786547.897,
        1732559343.73604+5028.79695]
QUAD = [-6.3706,-12.7512,31.8792,-.5532]+[0.]*8+[-6.8084]


def candidates(folder):
    old = [abs(v) for v in S._ShouXingUtil__XL1[0][2::6]]
    for filename, checksum in INPUT.items():
        data = (folder / filename).read_bytes()
        assert hashlib.sha256(data).hexdigest() == checksum, filename
        lines = data.decode('ascii').splitlines()
        assert int(lines[0]) == len(lines)-1
        for line, text in enumerate(lines[1:], 2):
            row = list(map(float, text.split()))
            if filename == 'elp_main.long':
                vector, amp, offset = row[:4]+[0.]*9, row[4]/ARC, 0.
            else:
                vector, amp, offset = row[:13], row[13]/ARC, row[14]
            def dot(coeff):
                return sum(a*b for a, b in zip(vector, coeff, strict=True))*ARC
            phase, rate, quad = dot(INITIAL)+offset, dot(RATE), dot(QUAD)
            if rate < 0:
                rate, phase, quad, amp = -rate, -phase, -quad, -amp
            if amp < 0:
                amp = -amp
                phase += math.pi
            if min(abs(x-rate) for x in old) > .008:
                yield amp, phase % math.tau, rate, quad, filename, line


def generate(folder):
    selected = sorted(candidates(folder), key=lambda x: -x[0])[:300]
    b = b''.join(struct.pack('<HHIh', round(a*1e6), round(p*1e4),
                             round(v*5e4), round(q*1e7))
                 for a,p,v,q,_,_ in selected)
    assert hashlib.sha256(b).hexdigest() == PACKED
    assert sum(t[4]=='elp_main.long' for t in selected) == 57
    assert selected[1][4:] == ('elp_pert.longT0', 254)
    return b


if __name__ == '__main__':
    target = Path(sys.argv[2])
    with target.open('xb') as f:
        f.write(generate(Path(sys.argv[1])))
    print(target, target.stat().st_size, PACKED)
