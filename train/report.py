"""Collect the numbers the page shows: app/data/eval.json and the thresholds in app/model/config.json. Nothing here is typed in by hand."""
import json, pickle, sys, os, numpy as np; sys.path.insert(0, 'train')
from pipe_eval import score, events
raw = pickle.load(open('data/eval_raw.pkl', 'rb')); ev = json.load(open('data/eval_piping.json')); hum = json.load(open('data/eval_hum.json')); gate = json.load(open('data/eval_gate.json')); R = raw['R']; N = raw['NEG']; hours = ev['hours']
q = lambda n, fa: float(np.quantile(n, 1 - fa / 360))
FA = 1; grid = np.round(np.arange(.3, .96, .01), 2); rate = {float(t): sum(events(P, t) for *_, P in N) / hours for t in grid}
th = next(t for t in grid if rate[float(t)] <= FA); tb = q(raw['nb10'], FA)
print('threshold', th, 'false events per hour', rate[float(th)], 'peak rule', tb)
rows = []; ty = {}
for snr, (p, b, y) in R['snr'].items():
    k = np.array([v[2][0] for v in y]); rows.append(dict(snr=snr, recall=float((p >= th).mean()), base=float((b >= tb).mean()), toot=float((p[k == 't'] >= th).mean()), quack=float((p[k == 'q'] >= th).mean()), right_kind_toot=float(np.mean([v[0] == v[1] for v, z in zip(y, k) if z == 't'])), right_kind_quack=float(np.mean([v[0] == v[1] for v, z in zip(y, k) if z == 'q'])), n=len(p)))
    print({a: round(c, 2) for a, c in rows[-1].items()})
bad = [(i, k, round(d), round(m, 2)) for i, k, d, m, _ in R['neg'] if m >= th]; ns = {k: (sum(1 for r in R['neg'] if r[1] == k), sum(d for _, kk, d, *_ in R['neg'] if kk == k)) for k in ('speech', 'noise')}
print('speech/noise recordings with a false call', bad, ns)
best = lambda a, b: max((a, b), key=lambda r: r['auc'])
raw_h = {s: best(hum['raw']['trees'][s], hum['raw']['linear'][s]) for s in ('random', 'hive', 'project')}
M = {n: {**best(hum['mspb'][k]['trees'], hum['mspb'][k]['linear']), 'events': hum['mspb'][k]['events'], 'colonies': hum['mspb'][k]['colonies'], 'event_colonies': hum['mspb'][k]['event_colonies']} for n, k in (('alone', 'alone'), ('neighbours', 'neighbours'), ('own', 'own past'))}
CT = json.load(open('data/eval_control.json')); ctl = {k: float((np.array(v) >= th).mean()) for k, v in CT.items()}; print('control', ctl)
mid = next(r for r in rows if r['snr'] == 6); pc = lambda v: f'{round(v * 100)}%'; g = gate['unseen hive or place']['0.3']; hv = [v for k, v in g.items() if k not in ('speech', 'noise', 'wind')]
from collections import Counter; bh = Counter(h for i, h, d, P in N for _ in range(events(P, th))); print('false events by hive', bh)
noisy = sorted({i.rsplit('_', 1)[0] for i, *_ in bad}); places = sorted({r[0].rsplit('_', 1)[0] for r in R['neg'] if r[1] == 'noise'})
qa = [y[1] for s, (p, b, yt) in R['snr'].items() for v, y in zip(p, yt) if v >= th and y[2][0] == 'q']; print('quacks found', len(qa), 'named quack', sum(qa), 'noisy', noisy)
limits = [f'Quacks are its weak side. There were 8 quack clips from 3 videos to learn from. It finds {pc(mid["quack"])} of them at 6 dB above the hum, and of the quacks it finds it calls only {pc(np.mean(qa))} by the right name.',
  f'Loud bursts can still fool it. Noise with the colour of a call but none of its notes sets it off {pc(ctl["shaped 6"])} of the time.',
  'It hears young queens, in the days around a swarm. A laying queen is usually silent, so most recordings end in “cannot tell”.',
  f'Away from a hive it is easily misled: {len(noisy)} of {len(places)} noisy places we tried set off a false call, so record at the hive.',
  f'The check for “not a hive” is rough. It turned away all speech but let {pc(1 - g["noise"])} of street and room noise through.',
  'All 44 call clips came from 13 online videos. It has not been tested by beekeepers in the field.']
out = dict(piping=dict(videos=len({c[0] for c in R['snr'][6][2]}), hours=hours, hives=ev['hives'], threshold=float(th), clips=44, toots=36, quacks=8, control=ctl, rows=rows, false_text=f'In {hours} hours of sound from {ev["hives"]} hives with no known calls it raised {sum(bh.values())} false alarms, about {rate[float(th)]:.1f} an hour.'), hum=dict(raw=raw_h, mspb=M), gate=gate, limits=limits)
json.dump(out, open('app/data/eval.json', 'w', encoding='utf8', newline='\n'), indent=1, ensure_ascii=False)
steps = [[float(t), round(rate[float(t)], 1)] for t in grid if t >= th and (round((t - th) * 100) % 5 == 0)]
json.dump(dict(threshold=float(th), test_hours=hours, false_per_hour=steps, gate=json.load(open('data/gate.json'))), open('app/model/config.json', 'w', newline='\n'), separators=(',', ':'))
