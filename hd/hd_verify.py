"""Find decor images (zones/games PNG/JPG) whose HD version is black/noisy and redo only those.

    py hd_verify.py <Game folder> [--engine auto|esrgan|lanczos] [--model realesrgan-x4plus-anime] [--check-only]

Works whether the decors are plain upscaled images (hd.txt) or baked into SWF wrappers (hd.txt.baked + hd_upscaled).
"""
import os, sys, argparse, shutil
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd_upscale as H, hd_bake as B

def flat(im):
    im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, (128, 128, 128, 255)); bg.alpha_composite(im); return bg.convert('RGB')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('game'); ap.add_argument('--engine', default='auto')
    ap.add_argument('--model', default='realesrgan-x4plus-anime'); ap.add_argument('--check-only', action='store_true'); a = ap.parse_args()
    game = a.game; hd = os.path.join(game, 'hd'); orig = os.path.join(game, 'hd_original'); keep = os.path.join(game, 'hd_upscaled')
    lst = os.path.join(hd, 'hd.txt'); baked = False
    if not os.path.exists(lst): lst += '.baked'; baked = True
    if not os.path.exists(lst): sys.exit('rien a verifier (pas de hd.txt)')
    L = open(lst, encoding='utf-8').read().splitlines(); factor = int(float(L[0])); files = [x.strip() for x in L[1:] if x.strip()]
    bad = []
    for n, f in enumerate(files):
        o = os.path.join(orig, f.replace('/', os.sep)); u = os.path.join(keep, f.replace('/', os.sep)) if baked else os.path.join(game, f.replace('/', os.sep))
        if not (os.path.exists(o) and os.path.exists(u)): continue
        try:
            io = Image.open(o); io.load(); iu = Image.open(u); iu.load()
            if iu.size == io.size: continue
            if H.bad_output(flat(io), flat(iu)): bad.append(f)
        except Exception: continue
        if (n + 1) % 500 == 0: print('  verifie %d/%d' % (n + 1, len(files)), flush=True)
    print('%d image(s) ratee(s) sur %d' % (len(bad), len(files)))
    for f in bad[:40]: print('  ', f)
    if a.check_only or not bad: return
    eng = a.engine
    if eng == 'auto': eng = 'esrgan' if os.name == 'nt' else 'lanczos'
    exe = H.get_esrgan() if eng == 'esrgan' else None
    pre = []
    for f in bad:
        im = Image.open(os.path.join(orig, f.replace('/', os.sep))); im.load()
        has_a = im.mode in ('RGBA', 'LA', 'PA') or (im.mode == 'P' and 'transparency' in im.info)
        im2 = im.convert('RGBA') if has_a else im.convert('RGB'); al = im2.getchannel('A') if has_a else None
        rgb = im2.convert('RGB')
        if has_a: rgb = H.bleed(rgb, al)
        pre.append((rgb, al))
    if eng == 'esrgan': bigs = H.esrgan_batch(exe, a.model, factor, [r for r, _ in pre], batch=40)
    else: bigs = (r.resize((r.width * factor, r.height * factor), Image.LANCZOS) for r, _ in pre)
    for f, (rgb, al), big in zip(bad, pre, bigs):
        u = os.path.join(keep, f.replace('/', os.sep)) if baked else os.path.join(game, f.replace('/', os.sep)); os.makedirs(os.path.dirname(u), exist_ok=True)
        if al is not None: big = big.convert('RGBA'); big.putalpha(al.resize(big.size, Image.LANCZOS))
        if u.lower().endswith(('.jpg', '.jpeg')): big.convert('RGB').save(u, quality=95, subsampling=0)
        else: big.save(u)
        if baked:
            p = os.path.join(game, f.replace('/', os.sep)); open(p + '.tmp', 'wb').write(B.make_swf(open(u, 'rb').read(), factor)); os.replace(p + '.tmp', p)
    print('refait : %d image(s)' % len(bad))

if __name__ == '__main__': main()
