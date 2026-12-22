"""Put the measured numbers into README.md and submission/devpost.md, so that text and results cannot drift apart."""
import json, shutil
E = json.load(open('app/data/eval.json', encoding='utf8')); H = json.load(open('docs/results/eval_hum.json')); p = E['piping']; h = E['hum']; f = lambda v: f'{v:.2f}'; pc = lambda v: f'{round(v * 100)}%'; ci = lambda r: f'{f(r["auc"])} ({f(r["ci"][0])} to {f(r["ci"][1])})'
old = json.load(open('docs/results/control_before_decoys.json'))['shaped 6']; r6 = next(r for r in p['rows'] if r['snr'] == 6)
for n in ('eval_piping.json', 'eval_control.json'): shutil.copy('data/' + n, 'docs/results/' + n)
hum = '| Test | AUROC (95% interval) |\n|---|---|\n' + '\n'.join(f'| {n} | {ci(r)} |' for n, r in (('Random split, same hives in training and test', h['raw']['random']), ('Hives not in training', h['raw']['hive']), ('Projects not in training', h['raw']['project']), (f'MSPB, {h["mspb"]["alone"]["colonies"]} colonies not in training', h['mspb']['alone']), ('MSPB, compared with neighbouring hives', h['mspb']['neighbours']), ("MSPB, compared with the hive's own past", h['mspb']['own'])))
calls = '| Call against the hum | Toots found | Quacks found | Loudest-tone method, both |\n|---|---|---|---|\n' + '\n'.join(f'| {(str(r["snr"]) if r["snr"] <= 0 else "+" + str(r["snr"]))} dB | {pc(r["toot"])} | {pc(r["quack"])} | {pc(r["base"])} |' for r in p['rows'])
ctl = f'**Control.** The mixing itself could give the calls away. So noise with the colour of each call, but none of its notes, was mixed in the same way at 6 dB. It sets the detector off {pc(p["control"]["shaped 6"])} of the time. Before such decoys were added to the training it was {pc(old)}. The decoys are made the same way as this control, so it shows that the shortcut is closed and is not an independent test. Pieces of other hives set it off {pc(p["control"]["hive 6"])} of the time.'
dev = '| | Found |\n|---|---|\n' + f'| Toots (36 clips) | {pc(r6["toot"])} |\n| Quacks (8 clips) | {pc(r6["quack"])} |\n| Both kinds, by picking the loudest tone | {pc(r6["base"])} |\n| Noise without notes (should be 0%) | {pc(p["control"]["shaped 6"])} |\n\n{p["false_text"]}'
V = dict(HUM=hum, REC=H['raw']['trees']['hive']['recordings'], EV=h['mspb']['alone']['events'], EC=h['mspb']['alone']['event_colonies'], CALLS=calls + '\n\n' + ctl, FALSE=p['false_text'], LIM='\n'.join('- ' + t for t in E['limits']), HR=f(h['raw']['random']['auc']), HH=f(h['raw']['hive']['auc']), HN=f(max(h['mspb'][k]['auc'] for k in h['mspb'])), COL=h['mspb']['alone']['colonies'], OLD=pc(old), NEW=pc(p['control']['shaped 6']), DEV=dev)
for a, b in (('train/text/README.tpl.md', 'README.md'), ('train/text/devpost.tpl.md', 'submission/devpost.md')):
    s = open(a, encoding='utf8').read()
    for k, v in V.items(): s = s.replace(f'@@{k}@@', str(v))
    assert '@@' not in s, s[s.index('@@'):][:30]; open(b, 'w', encoding='utf8', newline='\n').write(s)
print('ok')
