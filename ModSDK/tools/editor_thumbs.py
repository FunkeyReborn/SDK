"""Previews of every animated (.swf) object for the level editor.

    py tools\\editor_thumbs.py <Game> [--ruffle <dir with ruffle.js>] [--out <dir>] [--only name.swf ...] [--force]

Each .swf in <Game>\\zones is played for a moment in Ruffle (headless Chrome, transparent background),
the picture is trimmed to what is drawn and saved as <Game>\\data\\editor_thumbs\\<name>.png and packed in <Game>\\data\\editor_thumbs.pack. The editor
(LevelEditor\\editor.html) then shows the real picture instead of a coloured frame.

Needs:  py -m pip install playwright pillow   (+ Google Chrome).  The editor still works without the previews.
"""
import argparse, http.server, os, struct, sys, threading, zlib, io, asyncio, json
from urllib.parse import unquote

def swf_size(path):
    d = open(path, 'rb').read(2048 * 64)
    sig = d[:3]
    body = d[8:]
    if sig == b'CWS':
        body = zlib.decompressobj().decompress(open(path, 'rb').read()[8:], 4096)
    elif sig != b'FWS':
        return None
    nb = body[0] >> 3
    bits = ''.join(format(b, '08b') for b in body[:1 + (nb * 4 + 7) // 8 + 1])[5:]
    v = [int(bits[i * nb:(i + 1) * nb], 2) for i in range(4)]
    return (v[1] - v[0]) // 20, (v[3] - v[2]) // 20

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:transparent}</style>
<script>window.RufflePlayer=window.RufflePlayer||{};window.RufflePlayer.config={publicPath:"/ruffle/",autoplay:"on",unmuteOverlay:"hidden",splashScreen:false,contextMenu:"off",letterbox:"off",warnOnUnsupportedContent:false,wmode:"transparent",logLevel:"error"};</script>
<script src="/ruffle/ruffle.js"></script></head><body><div id="c" style="position:absolute;left:0;top:0"></div>
<script>
window.show=function(url,w,h){const c=document.getElementById('c');c.innerHTML='';const p=window.RufflePlayer.newest().createPlayer();c.style.width=w+'px';c.style.height=h+'px';p.style.width=w+'px';p.style.height=h+'px';c.appendChild(p);p.load({url:url,wmode:'transparent'});};
</script></body></html>"""

def serve(game, ruffle, port):
    class H(http.server.SimpleHTTPRequestHandler):
        def translate_path(s, path):
            path = unquote(path.split('?')[0])
            if path.startswith('/ruffle/'): return os.path.join(ruffle, path[len('/ruffle/'):])
            return os.path.join(game, path.lstrip('/'))
        def do_GET(s):
            if s.path.split('?')[0] in ('/', '/thumb.html'):
                b = PAGE.encode(); s.send_response(200); s.send_header('Content-Type', 'text/html'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b); return
            super().do_GET()
        def log_message(s, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

async def run(a):
    from playwright.async_api import async_playwright
    from PIL import Image
    game = os.path.abspath(a.game)
    zones = os.path.join(game, 'zones')
    out = a.out or os.path.join(game, 'data', 'editor_thumbs')
    os.makedirs(out, exist_ok=True)
    pack_path = os.path.join(game, 'data', 'editor_thumbs.pack')
    def is_swf(n):
        # many ".png" files of the game are really Flash movies: look at the first bytes, not at the extension
        fp = os.path.join(zones, n)
        if not os.path.isfile(fp): return False
        if n.lower().endswith('.swf'): return True
        if not n.lower().endswith(('.png', '.jpg', '.jpeg', '.gif')): return False
        try:
            with open(fp, 'rb') as fh: return fh.read(3) in (b'FWS', b'CWS', b'ZWS')
        except OSError: return False
    names = a.only or sorted(n for n in os.listdir(zones) if is_swf(n))
    srv = serve(game, os.path.abspath(a.ruffle), a.port)
    async with async_playwright() as pw:
        kw = {'args': ['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader']}
        if a.chrome: kw['executable_path'] = a.chrome
        try:
            br = await pw.chromium.launch(**kw)
        except Exception:
            kw.pop('executable_path', None)
            br = None
            for ch in ('chrome', 'msedge'):
                try: br = await pw.chromium.launch(channel=ch, **kw); break
                except Exception: pass
            if br is None: raise SystemExit('Chrome ou Edge introuvable.')
        pg = await br.new_page(viewport={'width': 1100, 'height': 900})
        await pg.goto('http://127.0.0.1:%d/thumb.html' % a.port)
        done = skipped = 0
        for n in names:
            dst = os.path.join(out, n.lower() + '.png')
            if os.path.exists(dst) and not a.force: skipped += 1; continue
            if not os.path.isfile(os.path.join(zones, n)): print('missing ', n); continue
            sz = swf_size(os.path.join(zones, n)) or (800, 600)
            w, h = max(8, min(sz[0], 1000)), max(8, min(sz[1], 880))
            await pg.evaluate('([u,w,h])=>window.show(u,w,h)', ['/zones/' + n, w, h])
            bb = None
            # some animations start empty (they wait a few seconds): look again later, up to ~9 s
            for k, t in enumerate((a.wait, a.wait * 2, 2500, 4500)):
                await pg.wait_for_timeout(t)
                png = await pg.screenshot(clip={'x': 0, 'y': 0, 'width': w, 'height': h}, omit_background=True)
                im = Image.open(io.BytesIO(png)).convert('RGBA')
                bb = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
                if bb: break
            if not bb: print('empty   ', n); continue
            im = im.crop(bb)
            sc = 1.0
            if max(im.size) > 640:
                sc = 640.0 / max(im.size)
                im = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.LANCZOS)
            im = im.quantize(colors=256, method=Image.FASTOCTREE, dither=Image.NONE)
            im.save(dst)
            # ox, oy: where the trimmed picture sits inside the stage (stage pixels); sc: preview size / real size
            json.dump({'ox': bb[0], 'oy': bb[1], 'w': w, 'h': h, 'sc': sc, 'pw': im.width, 'ph': im.height}, open(dst[:-4] + '.json', 'w'))
            done += 1
            print('ok      ', n, im.size)
        await br.close()
    srv.shutdown()
    # one file for the editor: 4 bytes = size of the JSON index, then the index, then every PNG
    idx, blobs, off = {}, [], 0
    for f in sorted(os.listdir(out)):
        if not f.endswith('.png'): continue
        meta = json.load(open(os.path.join(out, f[:-4] + '.json')))
        data = open(os.path.join(out, f), 'rb').read()
        meta['off'], meta['len'] = off, len(data)
        idx[f[:-4]] = meta
        blobs.append(data); off += len(data)
    head = json.dumps(idx, separators=(',', ':')).encode()
    with open(pack_path, 'wb') as fh:
        fh.write(struct.pack('<I', len(head))); fh.write(head)
        for b in blobs: fh.write(b)
    print('pack: %d previews, %.1f MB -> %s' % (len(idx), os.path.getsize(pack_path) / 1e6, pack_path))
    print('done %d, already there %d' % (done, skipped))

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('game'); ap.add_argument('--ruffle', default=os.path.join(os.path.dirname(__file__), '..', '..', 'Ruffle', 'ruffle'))
    ap.add_argument('--out'); ap.add_argument('--only', nargs='*'); ap.add_argument('--force', action='store_true')
    ap.add_argument('--wait', type=int, default=900); ap.add_argument('--port', type=int, default=8801); ap.add_argument('--chrome')
    asyncio.run(run(ap.parse_args()))
