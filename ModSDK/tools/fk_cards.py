"""Makes the missing Funkey cards of the mod menu (Funkeys tab).

    py tools\\fk_cards.py <Game> [--ruffle <dir with ruffle.js>] [--chrome <chrome.exe>] [--force]

The codex (misc\\codex\\pageNN.png) only has pictures for the collectible Funkeys. For every other one
(henchmen, Tach, Speed Racer series, kings, NPCs...) this plays the character's own movie
(funkeys\\<url>) in Ruffle, trims it and puts it on a parchment card -> misc\\codex\\auto_<id>.png.
The menu uses those automatically. Needs: py -m pip install playwright pillow  (+ Google Chrome).
"""
import argparse, asyncio, io, os, re, sys, http.server, threading
from urllib.parse import unquote
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rdf, editor_thumbs as et

CW, CH = 288, 404

def card(sprite, name):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    im = Image.new('RGB', (CW, CH), (222, 200, 160))
    px = im.load()
    for y in range(CH):
        for x in range(CW):
            d = ((x - CW / 2) ** 2 / (CW / 2) ** 2 + (y - CH / 2) ** 2 / (CH / 2) ** 2)
            k = min(1.0, d) ** 1.6
            px[x, y] = (int(236 - 58 * k), int(216 - 62 * k), int(176 - 70 * k))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, CW - 9, CH - 9), 10, outline=(120, 88, 52), width=3)
    d.rounded_rectangle((14, 14, CW - 15, CH - 15), 8, outline=(160, 124, 80), width=1)
    if sprite is not None:
        s = sprite.copy(); s.thumbnail((CW - 60, CH - 110), Image.LANCZOS)
        sh = Image.new('RGBA', s.size, (60, 40, 20, 0)); sh.putalpha(s.getchannel('A').point(lambda v: int(v * .35)))
        sh = sh.filter(ImageFilter.GaussianBlur(5))
        x = (CW - s.width) // 2; y = 26 + (CH - 110 - s.height) // 2
        im.paste(sh, (x + 4, y + 6), sh); im.paste(s, (x, y), s)
    else:
        try: big = ImageFont.truetype('arial.ttf', 120)
        except Exception:
            try: big = ImageFont.truetype('DejaVuSans-Bold.ttf', 120)
            except Exception: big = ImageFont.load_default()
        d.text((CW // 2, CH // 2 - 30), '?', fill=(170, 138, 96), font=big, anchor='mm')
    try: f = ImageFont.truetype('arial.ttf', 22)
    except Exception:
        try: f = ImageFont.truetype('DejaVuSans-Bold.ttf', 22)
        except Exception: f = ImageFont.load_default()
    w = d.textlength(name, font=f)
    d.text(((CW - w) / 2, CH - 56), name, fill=(86, 58, 30), font=f)
    return im

async def main(a):
    from playwright.async_api import async_playwright
    from PIL import Image
    game = os.path.abspath(a.game)
    t = rdf.decode(open(os.path.join(game, 'data', 'system', 'funkeys.rdf'), 'rb').read())
    urls = {}
    for m in re.finditer(r'<funkey\b([^>]*?)/?>', t):
        at = dict(re.findall(r'([\w-]+)="([^"]*)"', m.group(1)))
        if 'id' in at: urls[at['id']] = at.get('url', '')
    groups = open(a.groups, encoding='utf-8').read().strip().split(';')
    items = []
    for g in groups:
        f = g.split('|')
        if len(f) >= 3 and f[1] == '' and f[2] != '':   # a group with no codex page: card for its normal version
            items.append({'id': f[2], 'name': f[0], 'url': urls.get(f[2], '')})
    # the menu only needs one card per id that has no codex page
    out = os.path.join(game, 'misc', 'codex'); os.makedirs(out, exist_ok=True)
    todo = [i for i in items if a.force or not os.path.exists(os.path.join(out, 'auto_%s.png' % i['id']))]
    print(len(items), 'funkeys without codex page,', len(todo), 'cards to make')
    srv = et.serve(game, os.path.abspath(a.ruffle), a.port)
    async with async_playwright() as pw:
        kw = {'args': ['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader']}
        if a.chrome: kw['executable_path'] = a.chrome
        try: br = await pw.chromium.launch(**kw)
        except Exception:
            kw.pop('executable_path', None); br = None
            for ch in ('chrome', 'msedge'):
                try: br = await pw.chromium.launch(channel=ch, **kw); break
                except Exception: pass
            if br is None: raise SystemExit('Chrome ou Edge introuvable.')
        pg = await br.new_page(viewport={'width': 1100, 'height': 900})
        await pg.goto('http://127.0.0.1:%d/thumb.html' % a.port)
        for at in todo:
            spr = None; url = at.get('url', '')
            fp = os.path.join(game, 'funkeys', url) if url else ''
            if url and os.path.isfile(fp):
                sz = et.swf_size(fp) or (800, 600)
                k = max(1, min(8, int(min(900 / sz[0], 900 / sz[1])))); w, h = sz[0] * k, sz[1] * k
                await pg.evaluate('([u,w,h])=>window.show(u,w,h)', ['/funkeys/' + url, w, h])
                for t_ in (a.wait, 1500, 3000):
                    await pg.wait_for_timeout(t_)
                    png = await pg.screenshot(clip={'x': 0, 'y': 0, 'width': w, 'height': h}, omit_background=True)
                    im = Image.open(io.BytesIO(png)).convert('RGBA')
                    bb = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
                    if bb: spr = im.crop(bb); break
            card(spr, at.get('name', at['id'])).save(os.path.join(out, 'auto_%s.png' % at['id']))
            print('ok  ', at['id'], at.get('name'), '(picture)' if spr else '(no picture)')
        await br.close()
    srv.shutdown()

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('game')
    ap.add_argument('--ruffle', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Ruffle', 'ruffle'))
    ap.add_argument('--groups', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'funkey_groups.txt'))
    ap.add_argument('--chrome'); ap.add_argument('--force', action='store_true')
    ap.add_argument('--wait', type=int, default=2500); ap.add_argument('--port', type=int, default=8802)
    asyncio.run(main(ap.parse_args()))
