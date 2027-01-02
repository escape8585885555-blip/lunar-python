"""Alternate warmed solver batches. Timings exclude import, I/O and checks."""
import argparse
import csv
import itertools
import math
from pathlib import Path
import random
import statistics
import time
import sys
from variants import load, RESULTS
from verify import read


def batches(names, rounds, dest, extra=None):
    rows=read(RESULTS/'core_rows.csv')
    angles=[int(row['k'])*2*math.pi for row in rows]
    models={name:load(name,extra) for name in names}
    for model in models.values():
        for w in angles:
            model.msaLonT(w)
    if 'packed' in models:
        s=models['packed']
        def storage(terms):
            return sys.getsizeof(terms)+sum(sys.getsizeof(t)+sum(sys.getsizeof(v) for v in t)
                                            for t in terms)
        print('Grouped tuple bytes',storage(s._ShouXingUtil__EARTH_LONGITUDE)+
              storage(s._ShouXingUtil__MOON_LONGITUDE))
    rng=random.Random(395)
    permutations=list(itertools.permutations(names))
    timings={name:[] for name in names}
    with dest.open('x',newline='') as f:
        writer=csv.writer(f,lineterminator=chr(10))
        writer.writerow(['round','order',*[name+'_us' for name in names]])
        for i in range(rounds):
            rng.shuffle(angles)
            if len(names)>2 and i%len(permutations)==0:
                rng.shuffle(permutations)
            order=permutations[i%len(permutations)]
            for name in order:
                solve=models[name].msaLonT
                start=time.perf_counter_ns()
                for w in angles:
                    solve(w)
                timings[name].append((time.perf_counter_ns()-start)/1000/len(angles))
            writer.writerow([i,' '.join(order),*[timings[name][-1] for name in names]])
    for key,values in timings.items():
        ratios=[x/y for x,y in zip(values,timings['original'])]
        print(key,'median us',round(statistics.median(values),3),
              'median paired ratio',round(statistics.median(ratios),4))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--extra',type=Path)
    args=parser.parse_args()
    args.directory.mkdir(exist_ok=True)
    batches(('original','one_line'),6,args.directory/'one_line.csv')
    batches(('original','stream'),12,args.directory/'stream.csv')
    if args.extra:
        batches(('original','packed','extra'),18,args.directory/'packed.csv',args.extra)
