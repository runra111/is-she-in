"""Take the submission screenshots (1620 x 1080) from the running app. usage: python submission/make_shots.py"""
import os; from playwright.sync_api import sync_playwright as P
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots')
with P() as p:
    b = p.chromium.launch(channel='msedge', args=['--use-angle=d3d11', '--ignore-gpu-blocklist']); g = b.new_page(viewport={'width': 1440, 'height': 960}, device_scale_factor=1.125)
    code = lambda x: g.wait_for_function(f"document.body.dataset.verdict==='{x}' && document.getElementById('busy').hidden", timeout=60000)
    def shot(n, sel=None, off=30): g.mouse.move(720, 480); g.evaluate("([s,o])=>{document.documentElement.style.scrollBehavior='auto';scrollTo(0,s?document.querySelector(s).getBoundingClientRect().top+scrollY-o:0)}", [sel, off]); g.wait_for_timeout(2500); g.screenshot(path=f'{D}/{n}.png')
    def pick(x, w): g.evaluate("delete document.body.dataset.verdict"); g.select_option('#example', x); code(w)
    g.goto('http://127.0.0.1:8106/?nosw'); code('toot'); shot('1-toot'); g.click('#whybtn'); g.wait_for_function("/evidence lies/.test(document.getElementById('whytext').textContent)", timeout=60000); shot('2-why', '#calls', -70)
    pick('noqueen', 'none'); shot('3-cannot-tell'); shot('4-next', '#next', -70); shot('5-evidence', '#sure', -70); g.close()
    b.close()
