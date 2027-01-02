"""Project residuals onto one published argument. No measurement is used as a solver input."""
import csv
from datetime import date
from multiprocessing import Pool
from pathlib import Path
import struct
import sys
import numpy as np
from elp import generate, S, ARC
from phase import lon, SPK
from background import correction


def epoch(y):
    return (date(y, 1, 1) - date(2000, 1, 1)).days - .5


def residual(task):
    path, times = task
    with SPK.open(str(path)) as kernel:
        angle = lon(times, kernel, True) - lon(times, kernel)
    centuries = (times/36525).tolist()
    plain = np.array([S.msaLon(t, -1, -1) for t in centuries])
    err = angle - plain
    raw = np.arctan2(np.sin(err), np.cos(err))/ARC
    return np.stack([raw, raw - np.array(list(map(correction, centuries)))])


def measure(pool, kernel, days, terms):
    raw, previous = np.hstack(pool.map(residual, [(kernel,x) for x in np.array_split(days,60)]))
    T = days/36525
    def detrend(x):
        return x-np.polyval(np.polyfit(T,x,3),T)
    def wave(row):
        a,p,v,q = row
        return np.sin(p+T*(v+T*q))
    signal = wave(terms[1])
    def project(x):
        return 1000*np.dot(signal,detrend(x))/np.dot(signal,signal)
    effect = sum(t[0]*wave(t) for t in terms)
    return [len(days), *(round(project(x),6) for x in (raw, previous, previous-effect)),
            *(round(np.std(detrend(x))*1000,6) for x in (previous,previous-effect,previous+effect))]


if __name__=='__main__':
    directory, destination = map(Path,sys.argv[1:3])
    buf = generate(directory)
    terms = [(a/1e6,p/1e4,v/5e4,q/1e7) for a,p,v,q in struct.iter_unpack('<HHIh',buf)]
    print('ELP source row 254, period (days) / amplitude (mas) after quantization',
          36525*np.pi*2/terms[1][2],1000*terms[1][0])
    grid = np.arange(epoch(1901),epoch(2601)-2,2.)
    jitter = grid+np.random.default_rng(300).uniform(0,2,len(grid))
    samples = [
        ('1301-1900','de441_part-1.bsp',np.arange(epoch(1301),epoch(1901),2.)),
        ('1901-2600','de440.bsp',np.arange(epoch(1901)+.73,epoch(2601),2.)),
        ('1901-2600 jitter','de440.bsp',jitter)]
    with Pool(3) as pool, destination.open('x',newline='') as out:
        writer=csv.writer(out,lineterminator=chr(10))
        writer.writerow(['years','kernel','n','plain_mas','background_mas','remaining_mas',
                         'rms_before_mas','rms_after_mas','rms_reversed_mas'])
        for label,name,days in samples:
            result=measure(pool,directory/name,days,terms)
            print(label,result)
            writer.writerow([label,name,*result])
