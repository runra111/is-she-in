"""Record the real app and add captions, the offline Windows voice and the app's own sound. Writes submission/video.mp4"""
import os, sys, json, time, base64, subprocess, wave, shutil, imageio_ffmpeg
from playwright.sync_api import sync_playwright as P
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); T = 'submission/tmp/'; shutil.rmtree(T, ignore_errors=True); os.makedirs(T + 'f'); FF = imageio_ffmpeg.get_ffmpeg_exe()
E = json.load(open('app/data/eval.json', encoding='utf8')); pp = E['piping']; r6 = next(r for r in pp['rows'] if r['snr'] == 6); pc = lambda v: f'{round(v * 100)}%'; f2 = lambda v: f'{v:.2f}'; hr, hh = E['hum']['raw']['random']['auc'], E['hum']['raw']['hive']['auc']
SAY = dict(
 intro='That was a young queen bee, calling inside her hive.',
 why='To check for a queen, a beekeeper has to open the hive and search. In the days after a swarm, opening it can upset the way the colony keeps rival queens apart.',
 what='Is She In listens instead. Record the hive with a phone, or open a file. The sound never leaves the device.',
 comb='The comb is the sound. Left to right is time, bottom to top is pitch. Dark honey is loud, and white caps mark the call.',
 close='Here is the call up close. One long note, then a row of short ones. That is called tooting.',
 cells='To show its reasons, the page hides one patch of sound at a time and asks the network again. The outlined patches mattered most.',
 queen='Now a hive that has its queen, but no calls. Laying queens rarely call, so the honest answer is: cannot tell.',
 noq='And the same hive after its queen was gone. Again, it cannot tell. It never claims that a queen is missing.',
 hum=f'That choice comes from a failed test. Models were trained to judge the hum. Tested on the same hives, they scored {f2(hr)}. On hives they had not met, {f2(hh)}. That is guessing.',
 calls=f'Queen calls carry over better. On videos and hives kept out of training, the network finds {pc(r6["toot"])} of toots at 6 decibels above the hum. Quacks are harder: {pc(r6["quack"])}, from only 8 clips. Picking the loudest tone finds {pc(r6["base"])}.',
 next='Then it says what to do. Look for eggs, try a test frame, record again after a swarm. Every step names its source.',
 built='The network is small, 71 thousand parameters. It was trained in PyTorch on openly licensed recordings, and runs on JavaScript written for this project. After one visit it also works offline.',
 end='It learned from only 44 clips in 13 online videos, and noisy places can still fool it. So it supports an inspection and does not replace one. Is She In?')
json.dump(SAY, open(T + 'say.json', 'w', encoding='utf8'))
open(T + 'say.ps1', 'w', encoding='utf-8-sig').write("Add-Type -A System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SelectVoice((($s.GetInstalledVoices()|%{$_.VoiceInfo}|?{$_.Culture.Name -like 'en-*'}|sort {$_.Name -notlike '*Zira*'})[0]).Name); $s.Rate=0; $j=Get-Content -Raw -Encoding UTF8 'submission/tmp/say.json'|ConvertFrom-Json; foreach($p in $j.PSObject.Properties){$s.SetOutputToWaveFile((Join-Path (Get-Location) ('submission/tmp/'+$p.Name+'.wav'))); $s.Speak($p.Value)}; $s.Dispose()")
subprocess.run(['powershell', '-ExecutionPolicy', 'Bypass', '-File', T + 'say.ps1'], check=True)
D = {k: (lambda w: w.getnframes() / w.getframerate())(wave.open(f'{T}{k}.wav')) for k in SAY}; print('speech', round(sum(D.values())), 's')
frames = []; events = []; caps = []
with P() as p:
    b = p.chromium.launch(channel='msedge', args=['--use-angle=d3d11', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', '--hide-scrollbars'])
    k = b.new_page(viewport={'width': 1920, 'height': 120}); k.goto('http://127.0.0.1:8106/?nosw'); 
    for n, s in {'@toot-allan-2017.flac': '[The sound of a beehive. Recording by Gerard Allan, 2017]', **SAY}.items():
        parts = [q.strip() for q in s.replace('? ', '?|').replace('. ', '.|').split('|')]; o = [''] ; 
        for q in parts: o = o + [q] if len(o[-1]) + len(q) > 105 else o[:-1] + [(o[-1] + ' ' + q).strip()]
        o = [q for q in o if q]; tot = sum(map(len, o)); at = 0
        for i, q in enumerate(o):
            k.evaluate("t=>{document.body.innerHTML='<div style=\"position:fixed;inset:0;background:#12261f;color:#fcfbf6;display:grid;place-items:center;text-align:center;font:500 36px/1.25 Familjen,sans-serif;padding:0 60px\"><span></span></div>';document.querySelector('span').textContent=t}", q); k.evaluate('document.fonts.ready'); k.wait_for_timeout(120); fn = f'{T}c_{n[:5].strip("@")}_{i}.png'; k.screenshot(path=fn); d = D.get(n, 5.2) * len(q) / tot; caps.append((n, fn, at, at + d)); at += d
    k.close(); c = b.new_context(viewport={'width': 1536, 'height': 768}, device_scale_factor=1.25); g = c.new_page(); cdp = c.new_cdp_session(g)
    def fr(e): frames.append((e['metadata']['timestamp'], len(frames))); open(f'{T}f/{len(frames) - 1:05d}.jpg', 'wb').write(base64.b64decode(e['data'])); cdp.send('Page.screencastFrameAck', {'sessionId': e['sessionId']})
    code = lambda x: g.wait_for_function(f"document.body.dataset.verdict==='{x}' && document.getElementById('busy').hidden", timeout=60000)
    g.goto('http://127.0.0.1:8106/?nosw'); code('toot'); g.wait_for_timeout(1500); g.mouse.move(768, 745)
    g.add_style_tag(content='html{scroll-behavior:auto!important}'); g.evaluate("""()=>{const m=document.createElement('div');m.style.cssText='position:fixed;z-index:99;width:22px;height:22px;border-radius:50%;border:3px solid #12261f;background:#fcfbf6cc;left:0;top:0;pointer-events:none;transform:translate(1200px,720px)';document.body.append(m);addEventListener('mousemove',e=>m.style.transform=`translate(${e.clientX-11}px,${e.clientY-11}px)`);window.glide=(y,ms=1100)=>new Promise(r=>{const a=scrollY,t=performance.now();const f=n=>{const u=Math.min(1,(n-t)/ms),e=u<.5?2*u*u:1-2*(1-u)**2;scrollTo(0,a+(y-a)*e);u<1?requestAnimationFrame(f):r()};requestAnimationFrame(f)})}""")
    cdp.on('Page.screencastFrame', fr); cdp.send('Page.startScreencast', {'format': 'jpeg', 'quality': 92, 'maxWidth': 1920, 'maxHeight': 960}); g.wait_for_timeout(400); Z = time.time()
    now = lambda: time.time() - Z
    def say(n, gap=.5): events.append((n, now())); return now() + D[n] + gap
    def until(t): g.wait_for_timeout(max(0, (t - now()) * 1000))
    def click(sel):
        q = g.locator(sel).bounding_box(); g.mouse.move(q['x'] + q['width'] / 2, q['y'] + q['height'] / 2, steps=18); g.wait_for_timeout(150); g.mouse.click(q['x'] + q['width'] / 2, q['y'] + q['height'] / 2)
    def to(sel, off=40): g.evaluate("([s,o])=>glide(document.querySelector(s).getBoundingClientRect().top+scrollY-o)", [sel, off])
    def pick(x, want): g.evaluate("delete document.body.dataset.verdict"); g.select_option('#example', x); code(want)
    click('#play'); events.append(('@toot-allan-2017.flac', now())); g.wait_for_timeout(5200); click('#play'); events.append(('@stop', now())); e = say('intro'); until(e)
    e = say('why'); until(e); e = say('what'); q = g.locator('#rec').bounding_box(); g.mouse.move(q['x'] + 100, q['y'] + 30, steps=25); g.wait_for_timeout(1500); q = g.locator('#open').bounding_box(); g.mouse.move(q['x'] + 100, q['y'] + 30, steps=20); until(e)
    e = say('comb'); q = g.locator('#comb').bounding_box(); g.mouse.move(q['x'] + 260, q['y'] + 250, steps=20); g.mouse.move(q['x'] + 1050, q['y'] + 220, steps=70); until(e)
    e = say('close'); to('#calls'); until(e); e = say('cells'); click('#whybtn'); until(e)
    g.evaluate('glide(0)'); pick('queen', 'none'); e = say('queen'); until(e); pick('noqueen', 'none'); e = say('noq'); until(e)
    e = say('hum'); to('#proof .fig:nth-child(2)', 150); until(e); e = say('calls'); to('#proof .fig:nth-child(1)', 150); until(e)
    e = say('next'); to('#next'); until(e); e = say('built'); g.evaluate('glide(0)'); g.wait_for_timeout(300); pick('toot', 'toot'); until(e); e = say('end', 1.2); until(e); end = now(); cdp.send('Page.stopScreencast'); g.wait_for_timeout(300); b.close()
print('frames', len(frames), 'length', round(end, 1))
with open(T + 'list.txt', 'w') as f:
    ts = [t - Z for t, _ in frames]; s = max(0, max([i for i, t in enumerate(ts) if t <= 0] or [0]))
    for i in range(s, len(ts)): a = max(0, ts[i]); z = ts[i + 1] if i + 1 < len(ts) else end; f.write(f"file 'f/{i:05d}.jpg'\nduration {max(.001, z - a):.4f}\n")
    f.write(f"file 'f/{len(ts) - 1:05d}.jpg'\n")
at = dict(events); capd = sorted((at[k] + a, at[k] + z, fn) for k, fn, a, z in caps)
from PIL import Image
Image.new('RGB', (1920, 120), '#12261f').save(T + 'blank.png')
with open(T + 'caps.txt', 'w') as f:                                     # captions as a second picture track under the first
    t = 0
    for a, z, fn in capd:
        a = max(a, t)
        if a - t > .02: f.write(f"file 'blank.png'\nduration {a - t:.3f}\n")
        f.write(f"file '{os.path.basename(fn)}'\nduration {z - a:.3f}\n"); t = z
    f.write(f"file 'blank.png'\nduration {max(.1, end - t + 1):.3f}\nfile 'blank.png'\n")
cc = ['-f', 'concat', '-safe', '0', '-i']; cmd = [FF, '-v', 'error', '-y', *cc, T + 'list.txt', *cc, T + 'caps.txt']; au = []; n = 2
fl = ['[0:v]fps=30,scale=1920:960,setsar=1,format=yuv420p[a0]', '[1:v]fps=30,setsar=1,format=yuv420p[a1]', '[a0][a1]vstack=shortest=1[v]']
for k, t in events:
    if k == '@stop': continue
    if k[0] == '@': cmd += ['-i', 'app/audio/' + k[1:]]; d = at['@stop'] - t; fl.append(f"[{n}:a]atrim=0:{d:.3f},afade=t=out:st={d - 0.3:.3f}:d=0.3,highpass=f=250,volume=2,aresample=48000,adelay={int(t * 1000)}:all=1[s{n}]")
    else: cmd += ['-i', f'{T}{k}.wav']; fl.append(f"[{n}:a]aresample=48000,adelay={int(t * 1000)}:all=1[s{n}]")
    au.append(f'[s{n}]'); n += 1
fl.append(''.join(au) + f'amix=inputs={len(au)}:normalize=0,apad=whole_dur={end:.2f}[a]')
subprocess.run(cmd + ['-filter_complex', ';'.join(fl), '-map', '[v]', '-map', '[a]', '-t', f'{end:.2f}', '-c:v', 'libx264', '-crf', '19', '-preset', 'fast', '-threads', '4', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', 'submission/video.mp4'], check=True, timeout=500); print('done', os.path.getsize('submission/video.mp4') // 1024, 'kB')
