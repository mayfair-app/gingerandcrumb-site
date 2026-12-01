"""Render Ginger & Crumb Instagram posts (1080x1350 JPEG) into gingerandcrumb-site/src/social/.

Usage: python3 tools/social/render.py spec.json
spec.json is a list of posts. Each post: {"slug": "...", "kind": ..., ...}
  kind "photo":  {"photo": "<file in src/images/photos>", "label": "SHORT KICKER", "title": "Short title"}
  kind "card":   {"kicker": "...", "title": "...", "text": "...", "theme": "coral|ink|stripe|soft"}
  kind "review": {"quote": "<exact text from src/_data/testimonials.json>", "name": "<name from that file>"}
  kind "tips":   {"kicker": "BAKING TIP", "title": "...", "sub": "...", "tips": [["Tip title","Tip text"], x3], "cta": "...", "theme": ...}
Output files: <slug>.jpg (photo/card/review) or <slug>-1.jpg .. <slug>-4.jpg (tips).
Needs: pip install playwright --break-system-packages && python3 -m playwright install chromium (or Chrome at /usr/bin/google-chrome).
Rules: no dates or prices on images; real photos only; short titles (under ~22 characters for photo titles).
"""
import json, sys, os, asyncio, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'gingerandcrumb-site'))
PHOTOS = 'file://' + ROOT + '/src/images/photos/'
BADGE = 'file://' + ROOT + '/src/images/logo-gc.png'
OUT = ROOT + '/src/social/'
INK, CORAL, ROSE, STRIPE, SOFT, CREAM = '#5b3520', '#c45a55', '#e79c98', '#fdd0cf', '#fff0ef', '#fff8f4'
THEMES = {'coral': (CORAL, '#ffffff', CREAM), 'ink': (INK, '#ffffff', STRIPE), 'stripe': (STRIPE, INK, CORAL), 'soft': (SOFT, INK, CORAL), 'cream': (CREAM, INK, CORAL)}
FILT = 'filter: saturate(1.06) contrast(0.97) brightness(1.04) sepia(0.06)'

def frame(photo, label, title):
    return f'''<div style="width:1080px;height:1350px;box-sizing:border-box;position:relative;background:{CREAM};padding:28px;font-family:'Nunito',sans-serif">
<div style="width:100%;height:100%;border-radius:30px;overflow:hidden;position:relative">
<img src="{PHOTOS}{photo}" style="width:100%;height:100%;object-fit:cover;display:block;{FILT}">
<div style="position:absolute;left:0;right:0;bottom:0;height:260px;background:linear-gradient(0deg,rgba(91,53,32,0.55),rgba(91,53,32,0))"></div>
<div style="position:absolute;left:44px;bottom:44px;right:200px;display:flex;flex-direction:column;gap:10px">
<span style="align-self:flex-start;background:{CREAM};color:{CORAL};border-radius:999px;padding:8px 20px;font-size:22px;font-weight:900;letter-spacing:.14em">{label}</span>
<p style="margin:0;font-family:'Gloock',Georgia,serif;font-size:72px;line-height:1;color:#fff">{title}</p></div>
<img src="{BADGE}" style="position:absolute;right:36px;bottom:36px;width:130px;height:130px;display:block;filter:drop-shadow(0 6px 14px rgba(0,0,0,.25))">
</div></div>'''

def para(t, c, s=36): return f'<p style="margin:0;font-size:{s}px;line-height:1.4;color:{c};max-width:780px">{t}</p>'

def brand(theme, kicker, title, body, corner='', badge_num=None, title_size=92):
    bg, fg, acc = THEMES[theme]
    top = (f'<span style="width:140px;height:140px;border-radius:50%;background:{CORAL};color:#fff;display:grid;place-items:center;font-family:\'Gloock\',Georgia,serif;font-size:84px;line-height:1">{badge_num}</span>'
           if badge_num else f'<span style="background:{acc};color:{bg};border-radius:999px;padding:10px 26px;font-size:24px;font-weight:900;letter-spacing:.16em">{kicker}</span>')
    return f'''<div style="width:1080px;height:1350px;box-sizing:border-box;background:{CREAM};padding:28px;font-family:'Nunito',sans-serif">
<div style="width:100%;height:100%;box-sizing:border-box;border-radius:30px;background:{bg};color:{fg};padding:90px 80px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:30px;position:relative">
{corner}{top}
<p style="margin:0;font-family:'Gloock',Georgia,serif;font-size:{title_size}px;line-height:1.05">{title}</p>
{body}
<img src="{BADGE}" style="width:120px;height:120px;display:block;margin-top:10px"></div></div>'''

def counter(i, c): return f'<p style="position:absolute;right:60px;top:50px;margin:0;font-size:26px;font-weight:900;letter-spacing:.14em;color:{c}">{i}/4{" &rarr;" if i < 4 else ""}</p>'

def pages(p):
    k = p['kind']
    if k == 'photo': return [frame(p['photo'], p['label'], p['title'])]
    if k == 'card':
        bg, fg, acc = THEMES[p.get('theme', 'coral')]
        return [brand(p.get('theme', 'coral'), p['kicker'], p['title'], para(p['text'], fg))]
    if k == 'review':
        bg, fg, acc = THEMES['soft']
        return [brand('soft', '&#9733;&#9733;&#9733;&#9733;&#9733;', f'&ldquo;{p["quote"]}&rdquo;', para('&mdash; ' + p['name'], CORAL, 32), title_size=60 if len(p['quote']) < 140 else 48)]
    if k == 'tips':
        th = p.get('theme', 'coral'); bg, fg, acc = THEMES[th]
        out = [brand(th, p['kicker'], p['title'], para(p['sub'] + ' Swipe &rarr;', fg, 38), counter(1, acc))]
        shades = ['soft', 'cream', 'stripe']
        for i, (t, b) in enumerate(p['tips'], 1):
            extra = para(p['cta'], CORAL, 30) if i == 3 and p.get('cta') else ''
            out.append(brand(shades[i - 1], '', t, para(b, INK, 38) + extra, counter(i + 1, CORAL), badge_num=i, title_size=80))
        return out
    raise ValueError(k)

async def main(spec):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        kw = {'executable_path': '/usr/bin/google-chrome'} if os.path.exists('/usr/bin/google-chrome') else {}
        b = await pw.chromium.launch(**kw)
        pg = await b.new_page(viewport={'width': 1080, 'height': 1350})
        made = []
        for p in spec:
            ps = pages(p)
            for i, body in enumerate(ps, 1):
                html = f'<!doctype html><html><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Gloock&family=Nunito:wght@600;700;800;900&display=swap" rel="stylesheet"><style>body{{margin:0}}</style></head><body>{body}</body></html>'
                open('/tmp/gc_render.html', 'w').write(html)
                await pg.goto('file:///tmp/gc_render.html'); await pg.wait_for_timeout(900)
                name = p['slug'] + (f'-{i}' if len(ps) > 1 else '') + '.jpg'
                await pg.screenshot(path=OUT + name, type='jpeg', quality=90, clip={'x': 0, 'y': 0, 'width': 1080, 'height': 1350})
                made.append(name)
        await b.close()
    print('\n'.join(made))

if __name__ == '__main__':
    asyncio.run(main(json.load(open(sys.argv[1]))))
