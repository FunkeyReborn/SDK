r"""Render a whole zone (floor tiles + every object) to one picture, to check a layout without starting the game.

    py tools\\render_zone.py <Game> <zone id> <out.png> [--scale 0.4] [--busy] [--names]

Objects that are PNG are drawn from zones\; objects that are Flash movies use the previews of
data\\editor_thumbs.pack (see editor_thumbs.py).
"""
import fkenv  # puts FunkeyReborn/core on sys.path
import sys, os, re, json, struct, io, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rdf, make_zone as mz
import zlib
from PIL import Image, ImageDraw

def swf_image(path):
    """Image inside a .swf (the vanilla map tiles are named .jpg but are Flash files holding one JPEG)."""
    d = open(path, 'rb').read()
    if d[:3] not in (b'FWS', b'CWS'): return Image.open(path)
    body = d[8:] if d[:3] == b'FWS' else zlib.decompress(d[8:])
    pos = (5 + (body[0] >> 3) * 4 + 7) // 8 + 4
    while pos + 2 <= len(body):
        h = struct.unpack('<H', body[pos:pos + 2])[0]; t, l = h >> 6, h & 63; pos += 2
        if l == 63: l = struct.unpack('<I', body[pos:pos + 4])[0]; pos += 4
        if t in (21, 35):
            q = pos + 2; e = pos + l
            if t == 35: q += 4
            i = body.find(b'\xff\xd8\xff', q)
            return Image.open(io.BytesIO(body[i:e]))
        pos += l
    raise ValueError('no image')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('game'); ap.add_argument('zone'); ap.add_argument('out')
    ap.add_argument('--scale', type=float, default=0.4); ap.add_argument('--busy', action='store_true'); ap.add_argument('--names', action='store_true')
    ap.add_argument('--pack')
    a = ap.parse_args(); g = a.game; sc = a.scale
    t = rdf.decode(open(os.path.join(g, 'data', 'system', a.zone + '.rdf'), 'rb').read())
    lay = mz.attrs(re.search(r'<layout[^>]*>', t).group(0))
    W, H, tw, th = int(lay['w']), int(lay['h']), int(lay['tw']), int(lay['th'])
    zdir = os.path.join(g, 'zones'); low = {n.lower(): n for n in os.listdir(zdir)}
    im = Image.new('RGBA', (int(W * sc), int(H * sc)), (20, 20, 24, 255))
    path = lay['path'].rstrip('/')
    for r in range(-(-H // th)):
        for c in range(-(-W // tw)):
            f = os.path.join(zdir, path, '%d_%d.jpg' % (r, c))
            if os.path.exists(f):
                tile = swf_image(f).convert('RGBA'); tile = tile.resize((max(1, int(tile.width * sc)), max(1, int(tile.height * sc))))
                im.alpha_composite(tile, (int(c * tw * sc), int(r * th * sc)))
    pk = open(a.pack or os.path.join(g, 'data', 'editor_thumbs.pack'), 'rb').read() if os.path.exists(a.pack or os.path.join(g, 'data', 'editor_thumbs.pack')) else None
    idx, base = {}, 0
    if pk: n = struct.unpack('<I', pk[:4])[0]; idx = json.loads(pk[4:4 + n]); base = 4 + n
    G = mz.Grid(mz.attrs(re.search(r'<grid[^>]*>', t).group(0)))
    d = ImageDraw.Draw(im)
    if a.busy:
        for p in re.search(r'<busy>(.*?)</busy>', t, re.S).group(1).split(','):
            if ':' in p:
                x, y = map(int, p.split(':')); cx, cy = G.crd(x, y); cx *= sc; cy *= sc
                d.polygon([(cx, cy - 6 * sc * 2), (cx + 25 * sc, cy), (cx, cy + 12 * sc), (cx - 25 * sc, cy)], outline=(255, 60, 60, 255))
    objs = [mz.attrs(o) for o in re.findall(r'<object [^>]*/>', t)]
    objs.sort(key=lambda o: float(o['y']))
    miss = []
    for o in objs:
        x = float(o['x']) + float(o.get('offsetx', 0)); y = float(o['y']) + float(o.get('offsety', 0)); k = o['url'].lower()
        spr = None
        if k in idx:
            m = idx[k]; s = Image.open(io.BytesIO(pk[base + m['off']:base + m['off'] + m['len']])).convert('RGBA')
            s = s.resize((max(1, int(m['pw'] / m['sc'] * sc)), max(1, int(m['ph'] / m['sc'] * sc)))); spr = (s, x + m['ox'], y + m['oy'])
        elif k in low and not k.endswith('.swf'):
            try:
                s = swf_image(os.path.join(zdir, low[k])).convert('RGBA'); w = float(o.get('width') or s.width); h = float(o.get('height') or s.height)
                spr = (s.resize((max(1, int(w * sc)), max(1, int(h * sc)))), x, y)
            except Exception: pass
        if spr: im.alpha_composite(spr[0], (int(spr[1] * sc), int(spr[2] * sc)))
        else:
            miss.append(o['url']); w = float(o.get('width') or 30); h = float(o.get('height') or 30)
            d.rectangle([x * sc, y * sc, (x + w) * sc, (y + h) * sc], outline=(120, 160, 255, 255), width=2)
        if a.names: d.text((x * sc, y * sc), o.get('name', ''), fill=(255, 255, 255, 255))
    im.convert('RGB').save(a.out)
    print('objects', len(objs), 'without picture', len(miss), sorted(set(miss))[:10])

if __name__ == '__main__': main()
