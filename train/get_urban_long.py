"""Sample short excerpts from UrBAN (FRDR doi:10.20383/103.0972, CC BY 4.0) without downloading 1.3 TB.

Each archive is one gzip stream holding ~381 fifteen-minute WAV files in date order, so a byte
offset maps to a date. We open the archive at an offset, find the next deflate block by trial,
inflate forward until a tar header names a recording, keep SECONDS of that recording and hang up.
usage: get_urban.py CHUNK_FROM CHUNK_TO FRACTION [FRACTION ...]"""
import re, sys, os, zlib, wave, urllib.request, concurrent.futures as cf
import numpy as np
H = 'https://g-772fa5.cd4fe.0ec8.data.globus.org/1/published/publication_967/submitted_data/data/audio/beehives_2022/audio_2022_chunk_%d.tar.gz'
OUT = 'data/urban/long/'; os.makedirs(OUT, exist_ok=True); SECONDS = 880; Z = bytes(32768)
NAME = re.compile(rb'(\d\d-\d\d-\d{4}_\d\dh\d\d_HIVE-\d+)\.(?:wav|WAV)\0')
def shifted(b, s):
    if not s: return b
    a = np.frombuffer(b, np.uint8).astype(np.uint16); return ((a[:-1] >> s) | (a[1:] << (8 - s))).astype(np.uint8).tobytes()
def sync(b):
    """bit offset of a deflate block that inflates cleanly for 80 kB"""
    sh = [shifted(b, s) for s in range(8)]; arr = [np.frombuffer(x, np.uint8) for x in sh]
    for i in range(60000):
        for s in range(8):
            if arr[s][i] & 7 != 4 or (arr[s][i] >> 3) > 29: continue        # dynamic Huffman, not last
            try:
                d = zlib.decompressobj(-15, zdict=Z)
                if len(d.decompress(sh[s][i:i + 200000], 80000)) >= 80000: return i, s
            except zlib.error: pass
    return None
def one(a):
    c, f = a; url = H % c
    try:
        size = int(urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=60).headers['Content-Length'])
        o = int(size * f); r = urllib.request.urlopen(urllib.request.Request(url, headers={'Range': f'bytes={o}-{o + 60_000_000}'}), timeout=120)
        head = r.read(400000); p = sync(head)
        if not p: return f'{c} {f} no sync'
        i, s = p; d = zlib.decompressobj(-15, zdict=Z); prev = head[-1:]; buf = bytearray(d.decompress(shifted(head, s)[i:])); got = len(head); pos = 0; m = None
        need = 512 + 44 + SECONDS * 32000
        while True:
            if not m:
                m = NAME.search(buf, max(0, pos - 200)); pos = len(buf)
                if not m and len(buf) > 200000: del buf[:-1000]; pos = 0
            if m and not re.search(rb'(0[89]|1[0-3])-06-2022_\d\dh\d\d_HIVE-(3690|3693|3692|6)$', m.group(1)): r.close(); return f'{c} {f} skip {m.group(1).decode()} {got/1e6:.0f}MB'
            if m and len(buf) >= m.start() + need: break
            b = r.read(262144)
            if not b: return f'{c} {f} ended {got}'
            got += len(b); buf += d.decompress(shifted(prev + b, s) if s else b); prev = b[-1:]
        r.close(); n = m.group(1).decode(); w = bytes(buf[m.start() + 512:m.start() + need])
        if w[:4] != b'RIFF': return f'{c} {f} bad header {n}'
        j = w.index(b'data') + 8; ch, sr = np.frombuffer(w[22:24], '<u2')[0], np.frombuffer(w[24:28], '<u4')[0]; x = w[j:]; x = x[:len(x) // 2 * 2]
        with wave.open(OUT + n + '.wav', 'wb') as g: g.setnchannels(int(ch)); g.setsampwidth(2); g.setframerate(int(sr)); g.writeframes(x)
        return f'{c} {f:.4f} {n} sr{sr} ch{ch} {got/1e6:.1f}MB'
    except Exception as e: return f'{c} {f} {type(e).__name__} {e}'
if __name__ == '__main__':
    a, b = int(sys.argv[1]), int(sys.argv[2]); jobs = [(c, float(f)) for f in sys.argv[3:] for c in range(a, b)]
    with cf.ThreadPoolExecutor(4) as ex:
        for l in ex.map(one, jobs): print(l, flush=True)
