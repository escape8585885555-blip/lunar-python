"""Compute individual errors from reference.csv. Supply private extra.bin to include the 300-term experiment."""
import argparse
from collections import Counter
from datetime import datetime, timedelta
import csv
from math import pi
from pathlib import Path
import statistics
from variants import RESULTS, load

EPOCH = datetime(2000,1,1,12)
FIELDS = ['original','full_last','full_plus_300']


def read(path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def write(path,rows):
    with path.open('x',newline='',encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]),lineterminator=chr(10))
        writer.writeheader()
        writer.writerows(rows)


def refined(s, w, n, seed):
    t = seed
    for _ in range(3):
        t -= (s.msaLon(t,-1,n)-w)/(s.mv(t)-s.ev(t))
    return t


def tick(t,unit):
    return (t-EPOCH+timedelta(seconds=unit/2))//timedelta(seconds=unit)


def score(label,group,key):
    values = [abs(r[key]) for r in group]
    stats = dict(group=label,model=key,n=len(values),
                 mean_abs_s=round(statistics.mean(values),8),max_abs_s=max(values),
                 closer=sum(v<abs(r['original']) for v,r in zip(values,group)),
                 farther=sum(v>abs(r['original']) for v,r in zip(values,group)))
    for period,name in [(1,'second'),(60,'minute')]:
        old, new = [], []
        for r in group:
            ref=datetime.fromisoformat(r['utc8_scenario'])
            def same(field):
                return tick(ref,period)==tick(ref+timedelta(seconds=r[field]),period)
            old.append(same('original'))
            new.append(same(key))
        stats[name+'_match']=sum(new)
        stats[name+'_gain']=sum(b and not a for a,b in zip(old,new))
        stats[name+'_loss']=sum(a and not b for a,b in zip(old,new))
    return stats


def study(refs, extra):
    s = load('original')
    full = load('stream')
    packed = load('packed')
    if extra:
        ex = load('extra',extra)
    all_rows, cases = [], []
    assert [int(r['k']) for r in refs] == list(range(-346,1237))
    for ref in refs:
        k = int(ref['k'])
        w = k*(2*pi)
        t = (datetime.fromisoformat(ref['ref_tt'])-EPOCH).total_seconds()/86400
        def delta(v):
            return round((v*36525-t)*86400,8)
        orig, last = s.msaLonT(w), full.msaLonT(w)
        assert last == packed.msaLonT(w)
        row = dict(k=k,ref_tt=ref['ref_tt'],utc8_scenario=ref['utc8_scenario'],
                   original=delta(orig),full_last=delta(last))
        if extra:
            row['full_plus_300']=delta(ex.msaLonT(w))
        all_rows.append(row)
        a,b = row['original'],row['full_last']
        if abs(b)<=abs(a):
            continue
        c = delta(refined(s,w,60,orig))
        d = delta(refined(s,w,-1,orig))
        m,u,v = [float(ref[f]) for f in ('moon_arcsec','sun60_arcsec','sunfull_arcsec')]
        if abs(d)<=abs(c):
            reason='iteration_sensitive'
        elif abs(v)<abs(u):
            reason='solar_better'
            assert m*u>0 and abs(m-v)>abs(m-u)
        else:
            reason='solar_worse'
        cases.append(dict(**row, increase_s=round(abs(b)-abs(a),8),
                          move='crossed' if a*b<0 else 'same_side',
                          explanation=reason, orig_three_more_s=c,full_three_more_s=d,
                          moon_arcsec=m,sun60_arcsec=u,sunfull_arcsec=v,
                          phase60_arcsec=round(m-u,10),phasefull_arcsec=round(m-v,10)))
    return all_rows,cases


def verify(rows,filename):
    expected=read(RESULTS/filename)
    if filename == 'core_scores.csv' and not any(r['model']=='full_plus_300' for r in rows):
        expected = [r for r in expected if r['model']!='full_plus_300']
    assert len(rows)==len(expected), filename
    for row,known in zip(rows,expected,strict=True):
        for k,v in row.items():
            if isinstance(v,float):
                assert abs(float(known[k])-v)<1e-6,(filename,k,v,known[k])
            else:
                assert str(v)==known[k],(filename,k,v,known[k])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--extra',type=Path)
    p.add_argument('--reference',type=Path,default=RESULTS/'reference.csv')
    p.add_argument('--near',type=Path,default=RESULTS/'calls.txt')
    p.add_argument('--out',type=Path,help='Write a fresh report instead of checking the saved files')
    args=p.parse_args()
    rows,cases=study(read(args.reference),args.extra)
    calls=set(map(int,args.near.read_text().split()))
    near=[r for r in rows if r['k'] in calls]
    assert len(near)==len(calls)==52
    keys=FIELDS if args.extra else FIELDS[:2]
    totals=[score(label,group,k) for label,group in [('all',rows),('near',near)] for k in keys]
    for t in totals:
        print(*t.values())
    counts=Counter(r['explanation'] for r in cases)
    print('Declines:',len(cases),counts)
    for file,group in [('core_rows.csv',rows),('near_midnight.csv',near),
                       ('why395.csv',cases),('core_scores.csv',totals)]:
        if args.out:
            write(args.out/file,group)
        else:
            verify(group,file)
    if not args.out:
        print('All requested columns verified.')
