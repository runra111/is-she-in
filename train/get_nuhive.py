"""Fetch the queen-labelled NU-Hive / OSBH recordings (Zenodo 1321278, CC BY 4.0).
NU-Hive files are 10 minutes long; when one is missing only its first 30 MB are requested."""
import json, os, time, urllib.request, concurrent.futures as cf
d = json.load(open('data/z1321278.json', encoding='utf8')); D = 'data/nuhive/'; os.makedirs(D, exist_ok=True)
def get(f):
    k, s = f['key'], f['size']; big = k.startswith('Hive'); want = min(s, 30_000_000) if big else s
    if os.path.exists(D + k) and os.path.getsize(D + k) >= want: return
    for t in range(12):
        try:
            r = urllib.request.Request(f['links']['self'], headers={'Range': f'bytes=0-{want-1}'})
            b = urllib.request.urlopen(r, timeout=300).read()
            if len(b) >= want: open(D + k, 'wb').write(b); print('ok', k, flush=True); return
        except Exception as e: print('retry', t, k, e, flush=True)
        time.sleep(5 + 5 * t)
fs = [f for f in d['files'] if not f['key'].endswith('.pdf')]
fs.sort(key=lambda f: (f['key'].startswith('Hive'), f['size']))
with cf.ThreadPoolExecutor(3) as ex: list(ex.map(get, fs))
print('done', len(os.listdir(D)))
