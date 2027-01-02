"""Separate DE440/ERFA check outside and inside the main 128 years."""
import csv
from datetime import datetime
import math
from pathlib import Path
import statistics
import sys
import numpy as np
from phase import SPK, roots
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from variants import load

directory, output = map(Path,sys.argv[1:3])
k = np.arange(-1250,1900)
with SPK.open(str(directory/'de440.bsp')) as bsp:
    tt=roots(k,bsp,True)
def year(y):
    return (datetime(y,1,1)-datetime(2000,1,1,12)).total_seconds()/86400

with output.open('x',newline='') as f:
    w=csv.writer(f,lineterminator=chr(10))
    w.writerow(['year_range','variant','n','mean_abs','p95','max','farther'])
    for a,b in [(1901,1971),(1972,2099),(2100,2149)]:
        rows=[(int(n)*2*math.pi,float(t)) for n,t in zip(k,tt) if year(a)<=t<year(b+1)]
        for variant in ('original','stream','extra'):
            solver=load(variant,directory/'extra.bin')
            errs=[abs((solver.msaLonT(w0)*36525-t)*86400) for w0,t in rows]
            if variant=='original':
                baseline=errs
            w.writerow([f'{a}-{b}',variant,len(rows),statistics.mean(errs),
                        sorted(errs)[math.ceil(len(rows)*.95)-1],max(errs),
                        sum(e>u for e,u in zip(errs,baseline))])
