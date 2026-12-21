"""Verify both federal windows against the released panel and story table."""
from pathlib import Path
import csv, pickle, argparse
import numpy as np

def key(r):
    return tuple(str(r[k]) for k in ('reg','yr','sid'))

def check(folder):
    # Only use a trusted local pickle from the replication package.
    with (folder/'pre_stories_reclass_post.pkl').open('rb') as f:
        panel = [r for r in pickle.load(f) if 'pub_pure' in r]
    with (folder/'stories.csv').open(encoding='utf-8-sig', newline='') as f:
        table = list(csv.DictReader(f))
    records = {key(r):r for r in table}
    if len(records)!=len(table) or len(panel)!=len(records) or set(map(key,panel))!=set(records):
        raise ValueError('Story keys differ')
    full = inside = 0
    for r in panel:
        row = records[key(r)]
        start = min(r['pub'])
        end = max(r['pub']) + 48
        fe = np.asarray(r['fe'])
        if abs(start)>1e-8 or abs(end-r['T'])>1e-8 or abs(end-float(row['hours']))>1e-8:
            raise ValueError(('Window mismatch',key(r)))
        if not np.all((fe >= -3-1e-8) & (fe <= end+1e-8)):
            raise ValueError(('Out of bounds',key(r)))
        after = fe[(fe >= 0) & (fe <= r['T'])]
        if (len(after),len(fe)-len(after)) != (int(row['fe']),int(row['outside_fe'])):
            raise ValueError(('Count mismatch',key(r)))
        full += len(fe)
        inside += len(after)
    print('stories',len(panel),'full',full,'post_start',inside,'before',full-inside)

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path,nargs='?',default=Path('data_prepared'))
    check(parser.parse_args().folder)
