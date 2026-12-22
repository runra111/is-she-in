"""Cut the short example clips that ship with the page and write app/audio/examples.json"""
import subprocess, json, sys, numpy as np, imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe(); SR = 16000
def cut(src, out, ss=0, t=30, extra=()): subprocess.run([FF, '-v', 'error', '-y', '-ss', str(ss), '-t', str(t), '-i', *([src] if isinstance(src, str) else src), *extra, '-ac', '1', '-ar', str(SR), '-sample_fmt', 's16', '-c:a', 'flac', '-map_metadata', '-1', 'app/audio/' + out], check=True)
CO = '<a href="https://commons.wikimedia.org/wiki/File:QueenBeePiping2017.wav">Gerard Allan, Wikimedia Commons</a>, CC BY-SA 4.0'
NU = '<a href="https://zenodo.org/records/1321278">NU-Hive, Zenodo 1321278</a>, CC BY 4.0'
LS = '<a href="https://www.openslr.org/31/">LibriSpeech</a>, CC BY 4.0'
cut('data/commons/QueenBeePiping2017.wav', 'toot-allan-2017.flac')
cut('data/nuhive/Hive1_12_06_2018_QueenBee_H1_audio___15_00_00.wav', 'nuhive-1-queen.flac', 60, 40)
cut('data/nuhive/Hive1_31_05_2018_NO_QueenBee_H1_audio___15_00_00.wav', 'nuhive-1-no-queen.flac', 200, 40)
cut('data/other/sp/1462-170142-0008.flac', 'speech.flac', 0, 20)
# a drawn quack: no openly licensed recording was found, so this follows the published description (200-350 Hz, pulses under 0.2 s)
r = np.random.default_rng(3); n = SR * 10; x = np.zeros(n); t0 = 1.2
for bout in range(3):
    for k in range(9):
        d = r.uniform(.12, .17); m = int(d * SR); t = np.arange(m) / SR; f = 290 + r.normal(0, 4); g = np.sin(np.pi * np.arange(m) / m) ** .6
        i = int(t0 * SR); x[i:i + m] += g * sum(np.sin(2 * np.pi * f * h * t + h) * a for h, a in ((1, .5), (2, .8), (3, .6), (4, .5), (5, .3), (6, .15)))
        t0 += d + r.uniform(.07, .1)
    t0 += .9
hum = np.convolve(np.random.default_rng(4).normal(0, 1, n), np.hanning(60) / 30, 'same'); x = x * .14 + hum / np.abs(hum).max() * .05
subprocess.run([FF, '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'flac', 'app/audio/quack-synthetic.flac'], input=(np.clip(x, -1, 1) * 32767).astype('<i2').tobytes(), check=True)
E = [dict(id='toot', file='toot-allan-2017.flac', name='Young queen tooting', credit=CO, ref=True),
     dict(id='queen', file='nuhive-1-queen.flac', name='Hive with a queen, no calls', credit=NU, ref=True),
     dict(id='noqueen', file='nuhive-1-no-queen.flac', name='The same hive without a queen', credit=NU, ref=True),
     dict(id='quack', file='quack-synthetic.flac', name='Quacking, imitated by a computer', credit='Made by us from the published pitch and rhythm. We found no real one with an open licence.', ref=True, only_ref=True),
     dict(id='speech', file='speech.flac', name='A person talking, no hive', credit=LS, ref=False)]
json.dump(E, open('app/audio/examples.json', 'w', encoding='utf8', newline='\n'), indent=1)
