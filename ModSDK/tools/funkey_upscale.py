"""HD Funkeys: upscale the bitmaps stored INSIDE the character SWFs (funkeys/*.swf ...).

    python funkey_upscale.py <Game folder> [--factor 3] [--engine auto|esrgan|fsrcnn|lanczos]
                             [--model realesrgan-x4plus-anime] [--dirs funkeys CustomFunkeys] [--limit N] [--restore]

The Funkeys are frame-by-frame sprites: every frame is a tiny bitmap (about 55x62 px) painted as a *non smoothed*
bitmap fill, which is why they look pixelated when the window is bigger than 800x600. For every SWF this tool:
  - upscales each DefineBitsJPEG3 bitmap (RGB with the game's engine, alpha with Lanczos),
  - divides the bitmap fill matrices by the factor, so the size on screen does not change,
  - switches those fills to *smoothed* (0x43 -> 0x41, 0x42 -> 0x40).
Originals go to <Game>/hd_original/<dir>/ (shared with hd_upscale.py --restore). Already processed files are skipped
(<Game>/hd/funkeys_done.txt). A SWF this tool does not understand is left untouched and reported.
"""
import os, sys, io, zlib, struct, shutil, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import hd_upscale as H

# ---------------------------------------------------------------- bit helpers
class R:
    def __init__(s, d, bytepos): s.d = d; s.p = bytepos * 8
    def u(s, n):
        v = 0
        for _ in range(n):
            v = (v << 1) | ((s.d[s.p >> 3] >> (7 - (s.p & 7))) & 1); s.p += 1
        return v
    def s(s, n):
        v = s.u(n)
        if n and v >> (n - 1): v -= 1 << n
        return v
    def pos(s): return (s.p + 7) // 8

def write_bits(d, bitpos, n, val):
    if val < 0: val += 1 << n
    for i in range(n):
        bit = (val >> (n - 1 - i)) & 1; p = bitpos + i
        if bit: d[p >> 3] |= 0x80 >> (p & 7)
        else: d[p >> 3] &= ~(0x80 >> (p & 7)) & 0xFF

def matrix(r):
    """reads a MATRIX; returns (info, endbytepos)"""
    info = {}
    if r.u(1):
        n = r.u(5); info['nsb'] = n; info['sx_pos'] = r.p; sx = r.s(n); info['sy_pos'] = r.p; sy = r.s(n); info['sx'] = sx; info['sy'] = sy
    if r.u(1):
        n = r.u(5); info['nrb'] = n; info['r0_pos'] = r.p; r0 = r.s(n); info['r1_pos'] = r.p; r1 = r.s(n); info['r0'] = r0; info['r1'] = r1
    n = r.u(5); r.s(n); r.s(n)
    return info, r.pos()

# ---------------------------------------------------------------- shapes
class Unsupported(Exception): pass

def read_fill(d, pos, rgba, fills):
    ft = d[pos]; tp = pos; pos += 1
    if ft == 0: pos += 4 if rgba else 3
    elif ft in (0x10, 0x12, 0x13):
        _, pos = matrix(R(d, pos)); ng = d[pos] & 15; pos += 1 + ng * (5 if rgba else 4)
        if ft == 0x13: pos += 2
    elif ft in (0x40, 0x41, 0x42, 0x43):
        bid = struct.unpack_from('<H', d, pos)[0]; pos += 2
        info, pos = matrix(R(d, pos)); fills.append((tp, bid, info))
    else: raise Unsupported('fill type %#x' % ft)
    return pos

def read_styles(d, pos, t, fills):
    """FILLSTYLEARRAY + LINESTYLEARRAY at a byte position; bitmap fills are appended to `fills`"""
    rgba = t in (32, 83)
    cnt = d[pos]; pos += 1
    if cnt == 255 and t >= 22: cnt = struct.unpack_from('<H', d, pos)[0]; pos += 2
    for _ in range(cnt): pos = read_fill(d, pos, rgba, fills)
    lc = d[pos]; pos += 1
    if lc == 255 and t >= 22: lc = struct.unpack_from('<H', d, pos)[0]; pos += 2
    for _ in range(lc):
        if t == 83:
            pos += 2; f1 = d[pos]; pos += 2
            if (f1 >> 4) & 3 == 2: pos += 2
            if (f1 >> 3) & 1: pos = read_fill(d, pos, rgba, fills)
            else: pos += 4
        else: pos += 2 + (4 if rgba else 3)
    return pos

def parse_shape(d, t):
    """d: bytearray of a DefineShape/2/3/4 tag body. Returns the list of bitmap fills [(type_pos, bitmap_id, matrix_info)];
    raises Unsupported when the shape uses something we do not handle."""
    r = R(d, 2); n = r.u(5)
    for _ in range(4): r.s(n)
    pos = r.pos()
    if t == 83:
        r = R(d, pos); n = r.u(5)
        for _ in range(4): r.s(n)
        pos = r.pos() + 1
    fills = []
    pos = read_styles(d, pos, t, fills)
    nf, nl = d[pos] >> 4, d[pos] & 15; r = R(d, pos + 1)
    while True:
        if r.u(1):
            straight = r.u(1); nb = r.u(4) + 2
            if straight:
                if r.u(1): r.s(nb); r.s(nb)
                else: r.u(1); r.s(nb)
            else:
                for _ in range(4): r.s(nb)
        else:
            fl = r.u(5)
            if fl == 0: break
            if fl & 1: nb = r.u(5); r.s(nb); r.s(nb)
            if fl & 2: r.u(nf)
            if fl & 4: r.u(nf)
            if fl & 8: r.u(nl)
            if fl & 16:
                pos = read_styles(d, r.pos(), t, fills)
                nf, nl = d[pos] >> 4, d[pos] & 15; r = R(d, pos + 1)
    return fills

# ---------------------------------------------------------------- swf io
def read_swf(path):
    b = open(path, 'rb').read(); sig = b[:3]
    if sig == b'CWS': body = zlib.decompress(b[8:])
    elif sig == b'FWS': body = b[8:]
    else: raise ValueError('not a SWF (%r)' % sig)
    n = body[0] >> 3; hl = (5 + 4 * n + 7) // 8 + 4
    tags = []; p = hl
    while p < len(body):
        h = struct.unpack_from('<H', body, p)[0]; t = h >> 6; l = h & 63; p += 2
        if l == 63: l = struct.unpack_from('<I', body, p)[0]; p += 4
        tags.append([t, bytearray(body[p:p + l])]); p += l
    return b[3], body[:hl], tags

def write_swf(path, ver, head, tags):
    out = bytearray(head)
    for t, d in tags:
        if len(d) < 63 and t not in (): out += struct.pack('<H', t << 6 | len(d))
        else: out += struct.pack('<HI', t << 6 | 63, len(d))
        out += d
    hdr = b'CWS' + bytes([ver]) + struct.pack('<I', len(out) + 8)
    open(path + '.tmp', 'wb').write(hdr + zlib.compress(bytes(out), 9)); os.replace(path + '.tmp', path)   # atomic: a stop never leaves a half file

def decode_jpeg3(d):
    cid, ao = struct.unpack_from('<HI', d, 0)
    jp = bytes(d[6:6 + ao]); al = bytes(d[6 + ao:])
    im = Image.open(io.BytesIO(jp)).convert('RGB'); im.load()
    a = zlib.decompress(al) if al else b''
    alpha = Image.frombytes('L', im.size, a[:im.width * im.height]) if len(a) >= im.width * im.height else Image.new('L', im.size, 255)
    return cid, im, alpha

def encode_jpeg3(cid, rgb, alpha, q):
    buf = io.BytesIO(); rgb.save(buf, 'JPEG', quality=q, subsampling=0, optimize=True); jp = buf.getvalue()
    return bytearray(struct.pack('<HI', cid, len(jp)) + jp + zlib.compress(alpha.tobytes(), 9))

# ---------------------------------------------------------------- bitmaps
BM_TAGS = (6, 20, 21, 35, 36)

def decode_bitmap(t, d, tables):
    """-> (id, RGB image, alpha image) or raises Unsupported"""
    import numpy as np
    cid = struct.unpack_from('<H', d, 0)[0]
    if t == 35: return decode_jpeg3(d)
    if t in (21, 6):
        jp = bytes(d[2:])
        if jp[:4] == b'\xff\xd9\xff\xd8': jp = jp[4:]
        if t == 6:
            if tables is None: raise Unsupported('jpeg tables')
            jp = tables[:-2] + jp[2:] if tables[-2:] == b'\xff\xd9' else tables + jp[2:]
        im = Image.open(io.BytesIO(jp)).convert('RGB'); im.load()
        return cid, im, Image.new('L', im.size, 255)
    fmt = d[2]; w, h = struct.unpack_from('<HH', d, 3); pos = 7; ncol = 0
    if fmt == 3: ncol = d[pos] + 1; pos += 1
    raw = zlib.decompress(bytes(d[pos:]))
    if fmt == 3:
        k = 4 if t == 36 else 3; pal = np.frombuffer(raw[:ncol * k], np.uint8).reshape(ncol, k)
        stride = (w + 3) & ~3; idx = np.frombuffer(raw[ncol * k:ncol * k + stride * h], np.uint8).reshape(h, stride)[:, :w]
        idx = np.minimum(idx, ncol - 1); px = pal[idx]
        rgb = px[..., :3]; al = px[..., 3] if t == 36 else np.full((h, w), 255, np.uint8)
    elif fmt == 5:
        px = np.frombuffer(raw[:w * h * 4], np.uint8).reshape(h, w, 4)
        if t == 36:
            a = px[..., 0].astype(np.uint16); c = px[..., 1:].astype(np.uint16)
            rgb = np.where(a[..., None] > 0, np.minimum(c * 255 // np.maximum(a[..., None], 1), 255), 0).astype(np.uint8); al = px[..., 0]
        else: rgb = px[..., 1:]; al = np.full((h, w), 255, np.uint8)
    else: raise Unsupported('lossless format %d' % fmt)
    return cid, Image.fromarray(np.ascontiguousarray(rgb), 'RGB'), Image.fromarray(np.ascontiguousarray(al), 'L')

def is_animated(tags):
    """True when the file has a timeline with several frames (root or inside a sprite)"""
    if sum(1 for t, d in tags if t == 1) > 1: return True
    return any(t == 39 and struct.unpack_from('<H', d, 2)[0] > 1 for t, d in tags)

def bitmaps_by_id(path):
    ver, head, tags = read_swf(path); tb = next((bytes(d) for t, d in tags if t == 8), None); out = {}
    for t, d in tags:
        if t in BM_TAGS:
            try: cid, im, al = decode_bitmap(t, d, tb); out[cid] = (im, al)
            except Exception: pass
    return out

def bad_file(bak, p):
    """list of bitmap ids whose upscaled version does not look like the original (black / noisy)"""
    import numpy as np
    o = bitmaps_by_id(bak); n = bitmaps_by_id(p); bad = []
    for cid, (im, al) in o.items():
        if cid not in n: continue
        big = n[cid][0]
        if big.size == im.size: continue                       # not upscaled
        m = np.asarray(al) > 128
        if m.sum() < 16: continue
        a = np.asarray(im, dtype=np.float32)[m]; b = np.asarray(big.resize(im.size, Image.LANCZOS), dtype=np.float32)[m]
        mae = float(np.abs(a - b).mean()); sa = float(a.std()); sb = float(b.std())
        if mae > 16 or (sa > 8 and sb < 0.4 * sa) or (sb > 1.8 * sa + 12): bad.append(cid)
    return bad

# ---------------------------------------------------------------- one file
def process(src, dst, a, up_batch):
    ver, head, tags = read_swf(src)
    if getattr(a, 'static_only', False) and not src.lower().endswith('main.swf.orig') and is_animated(tags): return 'animated: left as is'
    if any(t in (46, 84) for t, d in tags): return 'morph shapes not supported'
    tables = next((bytes(d) for t, d in tags if t == 8), None)
    exported = set()
    for t, d in tags:                                  # ExportAssets: bitmaps that scripts may load by name keep their size
        if t == 56:
            n = struct.unpack_from('<H', d, 0)[0]; p = 2
            for _ in range(n):
                exported.add(struct.unpack_from('<H', d, p)[0]); p += 2
                while d[p]: p += 1
                p += 1
    bmps = {}; why = {}
    for i, (t, d) in enumerate(tags):
        if t in BM_TAGS:
            cid = struct.unpack_from('<H', d, 0)[0]
            try: cid, im, al = decode_bitmap(t, d, tables); bmps[cid] = (i, im, al)
            except Exception as e: why[cid] = 'bitmap: %s' % e
    if not bmps: return 'no bitmaps'
    users = {}; bad = set(c for c in bmps if c in exported)
    try:
        for i, (t, d) in enumerate(tags):
            if t in (2, 22, 32, 83):
                for fi in parse_shape(d, t):
                    if fi[1] in bmps:
                        if 'sx' not in fi[2]: bad.add(fi[1])        # implicit scale of 1: cannot be edited in place
                        users.setdefault(fi[1], []).append((i, fi))
    except Unsupported as e: return 'shape not supported (%s)' % e
    F = a.factor; big_skip = 0
    ids = []
    for c in bmps:
        if c not in users or c in bad: continue
        w, h = bmps[c][1].size
        if max(w, h) * F > 4000 or w * h * F * F > 12000000: big_skip += 1; continue
        ids.append(c)
    if not ids: return 'no usable bitmap'
    rgbs = [H.bleed(bmps[c][1], bmps[c][2]) for c in ids]
    bigs = list(up_batch(rgbs))
    for c, big in zip(ids, bigs):
        i, im, al = bmps[c]; w, h = im.size
        if big.size != (w * F, h * F): big = big.resize((w * F, h * F), Image.LANCZOS)
        tags[i][0] = 35
        tags[i][1] = encode_jpeg3(c, big.convert('RGB'), al.resize((w * F, h * F), Image.LANCZOS), a.quality)
        for si, (tp, bid, info) in users[c]:
            d = tags[si][1]
            write_bits(d, info['sx_pos'], info['nsb'], int(round(info['sx'] / F)))
            write_bits(d, info['sy_pos'], info['nsb'], int(round(info['sy'] / F)))
            if 'r0' in info:
                write_bits(d, info['r0_pos'], info['nrb'], int(round(info['r0'] / F)))
                write_bits(d, info['r1_pos'], info['nrb'], int(round(info['r1'] / F)))
            if d[tp] == 0x43: d[tp] = 0x41
            elif d[tp] == 0x42: d[tp] = 0x40
    write_swf(dst, ver, head, tags)
    return 'ok %d bitmaps%s%s' % (len(ids), ' (%d left as is: exported/too big/implicit scale)' % (len(bmps) - len(ids)) if len(bmps) > len(ids) else '', '')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('game'); ap.add_argument('--factor', type=int, default=3)
    ap.add_argument('--engine', default='auto'); ap.add_argument('--ncnn'); ap.add_argument('--model', default='realesrgan-x4plus-anime')
    ap.add_argument('--dirs', nargs='*', default=['funkeys', 'CustomFunkeys']); ap.add_argument('--quality', type=int, default=90)
    ap.add_argument('--limit', type=int, default=0); ap.add_argument('--restore', action='store_true')
    ap.add_argument('--verify', action='store_true', help='find already upscaled files with black/noisy images, put their original back and forget them (re-run to redo)')
    ap.add_argument('--static-only', action='store_true', help='leave animated files (several frames) untouched')
    ap.add_argument('--restore-animated', action='store_true', help='put back the ORIGINAL of every animated file in --dirs, keep the others upscaled')
    ap.add_argument('--main', action='store_true', help='also upscale the HUD inside Main.swf.orig (then run build.py)'); a = ap.parse_args()
    game = a.game; orig = os.path.join(game, 'hd_original'); done_f = os.path.join(game, 'hd', 'funkeys_done.txt')
    if a.verify:
        done = set(l.strip() for l in open(done_f).read().splitlines() if l.strip()) if os.path.exists(done_f) else set()
        redo = []
        for key in sorted(done):
            p = os.path.join(game, key.replace('/', os.sep))
            if key.endswith('main.swf.orig'): p = os.path.join(game, 'Main.swf.orig')
            bak = None
            for r, _, fs in os.walk(os.path.dirname(os.path.join(orig, key.replace('/', os.sep)))):
                for f in fs:
                    if f.lower() == os.path.basename(key): bak = os.path.join(r, f)
                break
            if not bak or not os.path.exists(p): continue
            try: bad = bad_file(bak, p)
            except Exception as e: print('  ? %s: %r' % (key, e)); continue
            if bad:
                print('RATE : %s (%d image(s) noire(s)/bruitee(s))' % (key, len(bad)), flush=True)
                shutil.copy2(bak, p); done.discard(key); redo.append(key)
        open(done_f, 'w').write('\n'.join(sorted(done)) + '\n')
        print('%d fichier(s) ratés remis a l original : relance HD_swf.bat / HD_funkeys.bat pour les refaire (avec la correction)' % len(redo)); return
    if a.restore_animated:
        n = 0
        for d in a.dirs:
            for r, _, fs in os.walk(os.path.join(orig, d)):
                for f in fs:
                    if not f.lower().endswith('.swf'): continue
                    b = os.path.join(r, f)
                    try: tg = read_swf(b)[2]
                    except Exception: continue
                    if is_animated(tg): shutil.copy2(b, os.path.join(game, os.path.relpath(b, orig))); n += 1
        print('animes remis a l\'original :', n); return
    if a.restore:
        for d in a.dirs:
            o = os.path.join(orig, d)
            for r, _, fs in os.walk(o):
                for f in fs:
                    if f.lower().endswith('.swf'): shutil.copy2(os.path.join(r, f), os.path.join(game, os.path.relpath(os.path.join(r, f), orig)))
        mo = os.path.join(orig, 'Main.swf.orig')
        if os.path.exists(mo): shutil.copy2(mo, os.path.join(game, 'Main.swf.orig'))
        if os.path.exists(done_f): os.remove(done_f)
        print('restored'); return
    eng = a.engine; exe = a.ncnn
    if eng == 'auto':
        eng = 'esrgan' if (a.ncnn or os.name == 'nt') else 'fsrcnn'
        if eng == 'fsrcnn':
            try: import cv2; cv2.dnn_superres
            except Exception: eng = 'lanczos'
    if eng == 'ncnn': eng = 'esrgan'
    if eng == 'esrgan' and not exe: exe = H.get_esrgan()
    print('engine:', eng, 'factor:', a.factor, flush=True)
    if eng == 'esrgan': up_batch = lambda imgs: H.esrgan_batch(exe, a.model, a.factor, imgs, batch=200)
    elif eng == 'fsrcnn': u1 = H.fsrcnn_engine(a.factor); up_batch = lambda imgs: (u1(i) for i in imgs)
    else: up_batch = lambda imgs: (i.resize((i.width * a.factor, i.height * a.factor), Image.LANCZOS) for i in imgs)
    done = set()
    if os.path.exists(done_f): done = set(l.strip() for l in open(done_f).read().splitlines() if l.strip())
    files = []
    for d in a.dirs:
        for r, _, fs in os.walk(os.path.join(game, d)):
            for f in sorted(fs):
                if f.lower().endswith('.swf'): files.append(os.path.join(r, f))
    if a.main and os.path.exists(os.path.join(game, 'Main.swf.orig')): files.insert(0, os.path.join(game, 'Main.swf.orig'))
    n = ok = 0
    todo = sum(1 for q in files if os.path.relpath(q, game).replace('\\', '/').lower() not in done)
    print('%d fichiers deja faits, %d a faire (Ctrl+C = pause, relancer reprend la ou ca s\'est arrete)' % (len(done), todo), flush=True)
    for p in files:
        rel = os.path.relpath(p, game).replace('\\', '/'); key = rel.lower()
        if key in done: continue
        if a.limit and n >= a.limit: break
        bak = os.path.join(orig, rel); os.makedirs(os.path.dirname(bak), exist_ok=True)
        if not os.path.exists(bak): shutil.copy2(p, bak + '.tmp'); os.replace(bak + '.tmp', bak)
        n += 1
        try: res = process(bak, p, a, up_batch)
        except KeyboardInterrupt:
            shutil.copy2(bak, p); print('pause : relance le meme .bat pour continuer'); return
        except Exception as e: res = 'error: %r' % (e,)
        if not res.startswith('ok'): shutil.copy2(bak, p)
        else: ok += 1
        done.add(key); print('[%d/%d] %s: %s' % (n, todo, rel, res), flush=True)
        os.makedirs(os.path.dirname(done_f), exist_ok=True); open(done_f, 'w').write('\n'.join(sorted(done)) + '\n')
    print('done: %d upscaled, %d skipped' % (ok, n - ok))

if __name__ == '__main__': main()
