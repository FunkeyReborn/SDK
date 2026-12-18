"""Bake the HD decors into the files.

Each image upscaled by hd_upscale.py (listed in Game\\hd\\hd.txt) is wrapped in a tiny SWF that shows the big
bitmap at the ORIGINAL size. The file keeps its name (.png/.jpg): Flash and Ruffle load a file by its content, so the
game is unchanged, nothing is rescaled while playing, and the `hd` mod is no longer needed (no per-frame scan).

    py hd_bake.py <Game folder> [--limit N] [--unbake]

 - uses the images already upscaled in place (factor = first line of Game\\hd\\hd.txt)
 - the originals stay in Game\\hd_original; the upscaled-but-not-wrapped copies are kept in Game\\hd_upscaled
 - progress in Game\\hd\\baked.txt (resumable); at the end hd.txt is renamed hd.txt.baked so the hd mod goes idle
 - --unbake puts the plain upscaled images back (and hd.txt), i.e. the previous "hd mod" mode
"""
import os, sys, struct, zlib, shutil
import numpy as np
from PIL import Image

def bits(vals):
    acc = n = 0
    for v, nb in vals:
        acc = (acc << nb) | (v & ((1 << nb) - 1)); n += nb
    pad = (-n) % 8
    return (acc << pad).to_bytes((n + pad) // 8, 'big')

def rect(xmax, ymax):
    nb = max(xmax, ymax).bit_length() + 1
    return bits([(nb, 5), (0, nb), (xmax, nb), (0, nb), (ymax, nb)])

def matrix_scale(s):
    f = int(round(s * 65536)); nb = f.bit_length() + 1
    return bits([(1, 1), (5, 5) if False else (nb, 5), (f, nb), (f, nb), (0, 1), (0, 5)])

def tag(code, body):
    if len(body) >= 63: return struct.pack('<HI', (code << 6) | 63, len(body)) + body
    return struct.pack('<H', (code << 6) | len(body)) + body

def make_swf(raw, factor):
    im = Image.open(__import__('io').BytesIO(raw)); w, h = im.size
    tw, th = int(round(w * 20 / factor)), int(round(h * 20 / factor))
    nb = max(tw, th).bit_length() + 1
    if nb > 17: raise ValueError('image too big')
    if raw[:2] == b'\xff\xd8' and im.mode in ('RGB', 'L'):
        bm = tag(21, struct.pack('<H', 1) + raw)                                   # DefineBitsJPEG2: the jpeg as is
    else:
        a = np.asarray(im.convert('RGBA'), dtype=np.uint16); al = a[..., 3:4]
        argb = np.concatenate([al, a[..., :3] * al // 255], axis=2).astype(np.uint8)   # premultiplied ARGB
        bm = tag(36, struct.pack('<HBHH', 1, 5, w, h) + zlib.compress(argb.tobytes(), 6))   # DefineBitsLossless2
    fill = b'\x41' + struct.pack('<H', 1) + matrix_scale(20.0 / factor)               # clipped, smoothed bitmap fill
    rec = [(0, 1), (0, 1), (0, 1), (1, 1), (0, 1), (1, 1), (nb, 5), (0, nb), (0, nb), (1, 1)]   # move to 0,0 + fill1
    for dx, dy in ((tw, 0), (0, th), (-tw, 0), (0, -th)):
        rec += [(1, 1), (1, 1), (nb - 2, 4), (1, 1), (dx, nb), (dy, nb)]
    rec += [(0, 6)]
    shape = tag(2, struct.pack('<H', 2) + rect(tw, th) + b'\x01' + fill + b'\x00' + b'\x10' + bits(rec))
    place = tag(26, bytes([0x02]) + struct.pack('<HH', 1, 2))
    body = rect(tw, th) + struct.pack('<HH', 30 << 8, 1) + bm + shape + place + tag(1, b'') + tag(0, b'')
    return b'FWS' + bytes([8]) + struct.pack('<I', len(body) + 8) + body

def main():
    a = [x for x in sys.argv[1:]]
    limit = None; unbake = '--unbake' in a
    if '--limit' in a: i = a.index('--limit'); limit = int(a[i + 1]); del a[i:i + 2]
    a = [x for x in a if not x.startswith('--')]
    if not a: sys.exit(__doc__)
    game = os.path.abspath(a[0]); hd = os.path.join(game, 'hd')
    lst = os.path.join(hd, 'hd.txt'); lstb = lst + '.baked'; done_f = os.path.join(hd, 'baked.txt'); keep = os.path.join(game, 'hd_upscaled')
    if unbake:
        n = 0
        for line in open(done_f, encoding='utf-8').read().splitlines() if os.path.exists(done_f) else []:
            s = os.path.join(keep, line.replace('/', os.sep))
            if os.path.exists(s): shutil.copy2(s, os.path.join(game, line.replace('/', os.sep))); n += 1
        if os.path.exists(lstb): os.replace(lstb, lst)
        if os.path.exists(done_f): os.remove(done_f)
        print('images remises (mode mod hd):', n); return
    if not os.path.exists(lst): sys.exit('hd\\hd.txt introuvable : lance d\'abord HD_upscale.bat (ou deja bake ?)')
    L = open(lst, encoding='utf-8').read().splitlines()
    factor = int(float(L[0])); files = [x.strip() for x in L[1:] if x.strip()]
    done = set(open(done_f, encoding='utf-8').read().splitlines()) if os.path.exists(done_f) else set()
    todo = [f for f in files if f not in done]
    if limit: todo = todo[:limit]
    print('facteur %d, %d images a traiter (%d deja faites)' % (factor, len(todo), len(done)))
    ok = bad = 0
    for i, f in enumerate(todo):
        p = os.path.join(game, f.replace('/', os.sep))
        try:
            raw = open(p, 'rb').read()
            if raw[:3] in (b'FWS', b'CWS'): done.add(f); continue
            swf = make_swf(raw, factor)
            k = os.path.join(keep, f.replace('/', os.sep)); os.makedirs(os.path.dirname(k), exist_ok=True)
            if not os.path.exists(k): shutil.copy2(p, k)
            open(p + '.tmp', 'wb').write(swf); os.replace(p + '.tmp', p)
            done.add(f); ok += 1
        except Exception as e:
            bad += 1; print('  ignore', f, e)
        if (i + 1) % 100 == 0:
            open(done_f, 'w', encoding='utf-8').write('\n'.join(sorted(done)) + '\n'); print('  %d/%d' % (i + 1, len(todo)), flush=True)
    open(done_f, 'w', encoding='utf-8').write('\n'.join(sorted(done)) + '\n')
    if not limit and all(f in done for f in files):
        os.replace(lst, lstb); print('hd.txt renomme en hd.txt.baked : le mod hd ne fait plus rien')
    print('fini : %d images emballees, %d ignorees' % (ok, bad))

if __name__ == '__main__': main()
