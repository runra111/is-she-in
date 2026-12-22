"""Main flow in a real browser (Edge) at 390 and 1440 px. usage: python tests/smoke.py [url]"""
import sys, os, json, wave, struct, math, tempfile
from playwright.sync_api import sync_playwright as P
url = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8106/'; root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bad = []; n = 0
def ok(c, t):
    global n; n += 1; print('ok  ' if c else 'FAIL', t)
    if not c: bad.append(t)
tmp = tempfile.mkdtemp()
def wav(name, f, s=12, sr=8000):
    p = os.path.join(tmp, name); w = wave.open(p, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, f(i / sr))) * 32767)) for i in range(s * sr))); w.close(); return p
with P() as p:
    b = p.chromium.launch(channel='msedge', args=['--use-angle=d3d11', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'])
    for w, h in ((1440, 900), (390, 844)):
        c = b.new_context(viewport={'width': w, 'height': h}, permissions=['microphone']); g = c.new_page(); err = []; ext = []
        g.on('console', lambda m: err.append(m.text) if m.type == 'error' else None); g.on('pageerror', lambda e: err.append(str(e))); g.on('request', lambda r: ext.append(r.url) if not r.url.startswith((url.split('/', 3)[0] + '//' + url.split('/')[2], 'blob:', 'data:')) else None)
        v = lambda: g.inner_text('#verdict'); code = lambda x: g.wait_for_function(f"document.body.dataset.verdict==='{x}' && document.getElementById('busy').hidden", timeout=60000)
        def pick(x): g.evaluate("delete document.body.dataset.verdict"); g.select_option('#example', x)
        g.goto(url); code('toot'); ok('calling' in v(), f'{w}: opens with a real recording and finds the toot'); ok(g.evaluate("document.documentElement.scrollWidth<=innerWidth"), f'{w}: no sideways scrolling')
        ok(g.is_visible('#c3') or g.is_visible('#c2'), f'{w}: comb is drawn'); g.click('#play'); g.wait_for_timeout(900); ok(float(g.input_value('#seek')) > .3, f'{w}: plays'); g.click('#play')
        g.click('#whybtn'); g.wait_for_function("/evidence lies/.test(document.getElementById('whytext').textContent)", timeout=60000); ok(True, f'{w}: explains which bands decided')
        for x, want in (('queen', 'none'), ('noqueen', 'none'), ('speech', 'odd')):
            pick(x)
            try: code(want); ok(True, f'{w}: example {x} -> {v()}')
            except Exception: ok(False, f'{w}: example {x} -> {v()} (wanted {want})')
        for f, want in ((wav('silent.wav', lambda t: 0), 'silent'),):
            g.evaluate("delete document.body.dataset.verdict"); g.set_input_files('#file', f); code(want); ok(True, f'{w}: silent file -> {v()}')
        t = os.path.join(tmp, 'x.wav'); open(t, 'wb').write(b'not audio'); g.set_input_files('#file', t); g.wait_for_function("/could not be opened/.test(document.getElementById('verdict').textContent)"); ok(True, f'{w}: broken file gives a clear message')
        g.click('#rec'); g.wait_for_function("/Recording 0:0[2-9]/.test(document.getElementById('verdict').textContent)", timeout=15000); g.evaluate("delete document.body.dataset.verdict"); g.click('#rec'); g.wait_for_function("document.body.dataset.verdict", timeout=60000); ok(True, f'{w}: microphone recording is analysed -> {v()}')
        ok(g.locator('#proof svg').count() == 2 and '13 online videos' in g.inner_text('#proof'), f'{w}: evidence charts are drawn')
        ok(not ext, f'{w}: nothing is sent to other hosts {ext[:2]}'); ok(not err, f'{w}: no console errors {err[:3]}')
        g.wait_for_function("navigator.serviceWorker.ready.then(()=>true)"); g.reload(); code('toot'); c.set_offline(True); g.reload(); code('toot'); ok(True, f'{w}: works offline after one visit'); c.close()
    g = b.new_page(viewport={'width': 1000, 'height': 800}, reduced_motion='reduce'); g.goto(url + '?view=flat&nosw'); g.wait_for_function("document.body.dataset.verdict==='toot'", timeout=60000); ok(g.is_visible('#c2') and not g.is_visible('#c3'), 'flat comb without WebGL')
    g.goto(url + '?nosw'); g.wait_for_function("document.body.dataset.verdict==='toot'", timeout=60000)
    g.keyboard.press('Tab'); ok(g.evaluate("getComputedStyle(document.activeElement).outlineStyle!=='none'"), 'focus is visible'); b.close()
print(f'{n - len(bad)} of {n} passed'); sys.exit(bool(bad))
