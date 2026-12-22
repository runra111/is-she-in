"""Sources for the piping model, grouped so that nothing crosses a fold: calls by YouTube video, hive sound by hive."""
import os, re, sys, json, zlib, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collect_io import load
VID = {}
for l in '''1 1|2 2 3 7 8 9 10 11|3 4 5 6|4 12 13 14 15 16 17 18|5 19 20|6 21 22 23 24|7 25 26|8 27|9 28 29 30|10 31|11 32|12 33 34 35|13 36 46'''.split('|'):
    v, *n = l.split(); VID.update({f'toot_{i}': int(v) for i in n})
VID.update({'quack_1': 1, 'quack_2': 1, 'quack_3': 2, 'quack_4': 2, 'quack_5': 2, 'quack_6': 10, 'quack_7': 10, 'quack_8': 10})
FOLD = {2: 0, 1: 1, 4: 2, 10: 3, 6: 4, 3: 1, 5: 3, 7: 4, 8: 0, 9: 2, 11: 3, 12: 1, 13: 4}       # videos -> 5 folds, quacks in folds 0, 1, 3
HF = {'NU-1': 0, 'NU-3': 1, 'CF003': 2, 'CJ001': 3, 'GH001': 4, 'CF001': 4, 'UB-3627': 0, 'UB-3628': 1, 'UB-3629': 2, 'UB-3631': 3, 'UB-3640': 4, 'UB-3690': 0, 'UB-3691': 1, 'UB-3692': 2, 'UB-3693': 3, 'UB-6': 4}
def calls():
    D = 'data/piping/x/piping_database/'; o = []
    for f in sorted(os.listdir(D)):
        k = f[:-4]
        if f.endswith('.wav'): o.append(dict(id=k, y=0 if k[0] == 't' else 1, video=VID[k], fold=FOLD[VID[k]], x=load(D + f)))
    return o
def hives():
    if os.path.exists('data/hive8k.npz'):
        z = np.load('data/hive8k.npz'); m = json.load(open('data/hive8k.json')); return [dict(r, x=z[str(i)].astype(np.float32) / 32768) for i, r in enumerate(m)]
    o = []; D = 'data/nuhive/'
    for f in sorted(os.listdir(D)):
        if f[-4:] not in ('.wav', '.mp3') or os.path.getsize(D + f) < 1e5: continue
        m = re.match(r'Hive(\d)_|((?:C[FJ]|GH)\d+) - ', f)
        if not m: continue
        h = 'NU-' + m.group(1) if m.group(1) else m.group(2); o.append(dict(id=f[:-4], hive=h, day=None, x=load(D + f, ss=0, t=600)))
    W = 'data/urban/wav/'
    for f in sorted(os.listdir(W)):
        d, h = re.match(r'(\d\d-\d\d-\d{4})_\d\dh\d\d_HIVE-(\d+)', f).groups(); day = d[6:] + '-' + d[3:5] + '-' + d[:2]
        o.append(dict(id=f[:-4], hive='UB-' + h, day=day, x=load(W + f)))
    for r in o: r['fold'] = HF[r['hive']]
    np.savez('data/hive8k.npz', **{str(i): (r['x'] * 32767).astype(np.int16) for i, r in enumerate(o)}); json.dump([{k: v for k, v in r.items() if k != 'x'} for r in o], open('data/hive8k.json', 'w'))
    return o
def others():
    o = []
    for f in sorted(os.listdir('data/other/x')): o.append(dict(id=f[:-4], kind='noise', x=load('data/other/x/' + f, t=90)))
    sp = sorted(os.listdir('data/other/sp')); by = {}
    for f in sp: by.setdefault(f.split('-')[0], []).append(f)
    for s, fs in by.items(): o.append(dict(id='speaker ' + s, kind='speech', x=np.concatenate([load('data/other/sp/' + f) for f in fs[:6]])))
    for r in o: r['fold'] = zlib.crc32(r['id'].split('_')[0].encode()) % 5
    return o
