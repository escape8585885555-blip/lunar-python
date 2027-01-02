"""Compare public calendar outputs and run the upstream suite in disposable copies."""
import argparse
import csv
from hashlib import sha256
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from variants import FILE, ROOT, RESULTS, PACKED_SHA, load, source


def worker():
    sys.path.insert(0, str(Path.cwd()))
    from lunar_python import LunarYear
    from lunar_python.util import ShouXingUtil as S
    fn = S.msaLonT
    calls = set()

    def instrument(w):
        calls.add(round(w/(2*math.pi)))
        return fn(w)

    S.msaLonT = staticmethod(instrument)
    with open('calendar.csv','w',newline='') as out:
        w = csv.writer(out,lineterminator=chr(10))
        for year in range(1972,2100):
            ly = LunarYear(year)
            w.writerow([year,ly.getLeapMonth(),*ly.getJieQiJulianDays()])
            for m in ly.getMonths():
                w.writerow([year,m.getYear(),m.getMonth(),m.getFirstJulianDay(),m.getDayCount()])
    Path('calls.txt').write_text(''.join(f'{v}'+chr(10) for v in sorted(calls)))


def run(mode, extra):
    with tempfile.TemporaryDirectory() as name:
        root = Path(name)
        shutil.copytree(ROOT/'lunar_python',root/'lunar_python',ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copytree(ROOT/'test',root/'test',ignore=shutil.ignore_patterns('__pycache__'))
        (root/FILE).write_text(source(mode), encoding='utf8')
        if mode=='extra':
            assert sha256(extra.read_bytes()).hexdigest()==PACKED_SHA
            shutil.copyfile(extra,(root/FILE).with_name('extra.bin'))
        def invoke(args):
            r = subprocess.run([sys.executable,'-BS',*args], cwd=root, text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if r.returncode:
                raise RuntimeError(r.stdout)
            return r.stdout
        # Each run starts in a new interpreter with the original tests.
        result = invoke(['-m','unittest','discover','-s','test','-p','*Test.py'])
        assert 'Ran 248 tests' in result and result.rstrip().endswith('OK'),result
        invoke([str(Path(__file__).resolve()),'--worker'])
        assert (root/'calls.txt').read_text()==(RESULTS/'calls.txt').read_text()
        digest = sha256((root/'calendar.csv').read_bytes()).hexdigest()
        print(mode, '248 OK, 52 distinct calls, calendar SHA256',digest,flush=True)
        return digest


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--extra',type=Path)
    parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.worker:
        worker()
        sys.exit()
    modes = ['original','stream','packed']+(['extra'] if args.extra else [])
    old = load('original')
    for name in ('stream','packed'):
        new = load(name)
        count=0
        for t in (-44.,-20.,-.5,0.,.01,9.999999,10.,10.001,20.,30.):
            for n in range(-2,450):
                for key in ('eLon','mLon'):
                    assert getattr(new,key)(t,n)==getattr(old,key)(t,n)
                    count+=1
        print(name,count,'exact longitude comparisons')
    assert len({run(x,args.extra) for x in modes})==1
