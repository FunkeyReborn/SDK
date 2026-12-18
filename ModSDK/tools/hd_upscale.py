
"""HD textures for U.B. Funkeys: upscale the game's external PNG/JPG art (zones/, games/ ...).

    python hd_upscale.py <Game folder> [--factor 2] [--engine auto|ncnn|fsrcnn|lanczos]
                         [--ncnn path\\to\\realesrgan-ncnn-vulkan.exe] [--dirs zones games] [--restore]

 - originals are copied once to <Game>/hd_original/ (same relative paths)
 - upscaled files replace the originals in place (same names)
 - <Game>/hd/hd.txt is written: first line = factor, then one relative path per line.
   The 'hd' mod reads it and scales each loaded image back down by 1/factor, so the layout is unchanged.
 - --restore puts the originals back and deletes hd/hd.txt.

Engines (best -> fastest):
   esrgan  Real-ESRGAN (GPU via Vulkan, best quality). Windows only: the engine (about 45 MB) is downloaded by
           the script itself into tools/realesrgan/. Images are processed in batches (one process per batch).
           --model realesrgan-x4plus-anime (default, painted/cartoon art), realesrgan-x4plus (more texture),
           realesr-animevideov3-x2 (faster, softer). The 4x result is reduced to --factor.
   ncnn    same, but with your own exe: --ncnn path\\to\\realesrgan-ncnn-vulkan.exe
   fsrcnn  small neural net via OpenCV (pip install opencv-contrib-python numpy). CPU, decent.
   lanczos Pillow only. Sharper edges than the game's stretch, but no new detail.
Alpha channels are handled separately (RGB is upscaled, alpha is resampled).
"""
import os, sys, shutil, argparse, subprocess, tempfile, urllib.request, zipfile

EXT = ('.png', '.jpg', '.jpeg')

def need_pil():
    try:
        from PIL import Image; return Image
    except ImportError:
        sys.exit('pip install pillow')

def fsrcnn_engine(factor):
    import cv2, numpy as np
    if factor not in (2, 3, 4): sys.exit('fsrcnn supports factor 2, 3 or 4')
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'FSRCNN_x%d.pb' % factor)
    if not os.path.exists(path):
        urllib.request.urlretrieve('https://raw.githubusercontent.com/Saafke/FSRCNN_Tensorflow/master/models/FSRCNN_x%d.pb' % factor, path)
    sr = cv2.dnn_superres.DnnSuperResImpl_create(); sr.readModel(path); sr.setModel('fsrcnn', factor)
    def up(rgb):  # rgb: PIL RGB image -> PIL RGB image
        from PIL import Image
        a = cv2.cvtColor(np.array(rgb), cv2.COLOR_RGB2BGR)
        return Image.fromarray(cv2.cvtColor(sr.upsample(a), cv2.COLOR_BGR2RGB))
    return up

def ncnn_engine(exe, factor):
    from PIL import Image
    def up(rgb):
        with tempfile.TemporaryDirectory() as t:
            i = os.path.join(t, 'i.png'); o = os.path.join(t, 'o.png'); rgb.save(i)
            subprocess.run([exe, '-i', i, '-o', o, '-n', 'realesrgan-x4plus-anime', '-s', '4'], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            r = Image.open(o).convert('RGB')
            if factor != 4: r = r.resize((rgb.width * factor, rgb.height * factor), Image.LANCZOS)
            return r
    return up


ESRGAN_URL = 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-windows.zip'

def get_esrgan():
    """path of realesrgan-ncnn-vulkan.exe, downloading it once next to this script."""
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'realesrgan')
    exe = os.path.join(d, 'realesrgan-ncnn-vulkan.exe')
    if os.path.exists(exe): return exe
    if os.name != 'nt': sys.exit('the Real-ESRGAN engine is a Windows exe: use --engine fsrcnn here')
    os.makedirs(d, exist_ok=True); z = os.path.join(d, 'esrgan.zip')
    print('downloading Real-ESRGAN (45 MB)...', flush=True)
    urllib.request.urlretrieve(ESRGAN_URL, z)
    with zipfile.ZipFile(z) as f: f.extractall(d)
    os.remove(z)
    if not os.path.exists(exe): sys.exit('realesrgan-ncnn-vulkan.exe not found after download')
    return exe

def bleed(rgb, alpha):
    """fill the colour of fully transparent pixels from their neighbours (no dark halos after upscaling)."""
    import cv2, numpy as np
    a = np.array(alpha); c = np.array(rgb).astype(np.float32)
    known = (a > 0).astype(np.float32)
    if known.min() > 0: return rgb
    from PIL import Image
    acc = c * known[..., None]; w = known.copy(); out = c.copy(); have = known > 0
    for k in (3, 7, 15, 31):
        sa = cv2.blur(acc, (k, k)); sw = cv2.blur(w, (k, k))
        fill = sa / np.maximum(sw, 1e-6)[..., None]
        m = (~have) & (sw > 1e-4)
        out[m] = fill[m]; have |= m
        acc = out * have[..., None]; w = have.astype(np.float32)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

def bad_output(small, big):
    """True when an upscaled image does not look like its source (black / noisy output seen on some GPUs)."""
    import numpy as np
    from PIL import Image
    a = np.asarray(small.convert('RGB'), dtype=np.float32)
    b = np.asarray(big.convert('RGB').resize(small.size, Image.LANCZOS), dtype=np.float32)
    mae = float(np.abs(a - b).mean()); sa = float(a.std()); sb = float(b.std())
    return mae > 16 or (sa > 8 and sb < 0.4 * sa) or (sb > 1.8 * sa + 12)

def esrgan_one(exe, model, scale, im, tile):
    from PIL import Image
    mdir = os.path.join(os.path.dirname(exe), 'models')
    with tempfile.TemporaryDirectory() as t:
        i = os.path.join(t, 'i.png'); o = os.path.join(t, 'o.png'); im.save(i)
        subprocess.run([exe, '-i', i, '-o', o, '-n', model, '-s', str(scale), '-m', mdir, '-f', 'png', '-t', str(tile)],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if not os.path.exists(o): return None
        big = Image.open(o).convert('RGB'); big.load(); return big

FALLBACKS = [0]

def esrgan_batch(exe, model, factor, imgs, batch=60):
    """imgs: list of PIL RGB images -> generator of upscaled PIL RGB images (same order).
    Each result is checked against its source: a black/noisy output is retried with small tiles, then replaced by a
    plain smooth resize (FALLBACKS counts them)."""
    from PIL import Image
    scale = 2 if model.endswith('x2') else 3 if model.endswith('x3') else 4
    mdir = os.path.join(os.path.dirname(exe), 'models')
    for b0 in range(0, len(imgs), batch):
        with tempfile.TemporaryDirectory() as t:
            i = os.path.join(t, 'i'); o = os.path.join(t, 'o'); os.makedirs(i); os.makedirs(o)
            for k, im in enumerate(imgs[b0:b0 + batch]): im.save(os.path.join(i, '%05d.png' % k), compress_level=1)
            r = subprocess.run([exe, '-i', i, '-o', o, '-n', model, '-s', str(scale), '-m', mdir, '-f', 'png'],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for k, im in enumerate(imgs[b0:b0 + batch]):
                f = os.path.join(o, '%05d.png' % k); tw, th = im.width * factor, im.height * factor
                big = None
                if os.path.exists(f):
                    big = Image.open(f).convert('RGB'); big.load()
                    if big.size != (tw, th): big = big.resize((tw, th), Image.LANCZOS)
                if big is None or bad_output(im, big):
                    big2 = esrgan_one(exe, model, scale, im, 64)
                    if big2 is not None:
                        if big2.size != (tw, th): big2 = big2.resize((tw, th), Image.LANCZOS)
                        if bad_output(im, big2): big2 = None
                    if big2 is None:
                        big2 = im.resize((tw, th), Image.LANCZOS); FALLBACKS[0] += 1
                        print('  (image %dx%d : sortie Real-ESRGAN noire/bruitee -> agrandissement classique)' % im.size, flush=True)
                    big = big2
                yield big

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('game'); ap.add_argument('--factor', type=int, default=2)
    ap.add_argument('--engine', default='auto'); ap.add_argument('--ncnn'); ap.add_argument('--restore', action='store_true')
    ap.add_argument('--model', default='realesrgan-x4plus-anime')
    ap.add_argument('--dirs', nargs='*', default=['zones', 'games'])
    ap.add_argument('--limit', type=int, default=0, help='test: only the first N images')
    a = ap.parse_args()
    Image = need_pil(); game = a.game; orig = os.path.join(game, 'hd_original'); hd = os.path.join(game, 'hd', 'hd.txt')
    if a.restore:
        if os.path.isdir(orig):
            for r, _, fs in os.walk(orig):
                for f in fs:
                    src = os.path.join(r, f); dst = os.path.join(game, os.path.relpath(src, orig)); shutil.copy2(src, dst)
        if os.path.exists(hd): os.remove(hd)
        print('restored'); return
    eng = a.engine; exe = a.ncnn
    if eng == 'auto':
        eng = 'esrgan' if (a.ncnn or os.name == 'nt') else 'fsrcnn'
        if eng == 'fsrcnn':
            try: import cv2; cv2.dnn_superres
            except Exception: eng = 'lanczos'
    if eng == 'ncnn': eng = 'esrgan'
    if eng == 'esrgan' and not exe: exe = get_esrgan()
    print('engine:', eng, ' factor:', a.factor, ' model:', a.model if eng == 'esrgan' else '-', flush=True)
    if eng == 'fsrcnn': up1 = fsrcnn_engine(a.factor)
    else: up1 = lambda im: im.resize((im.width * a.factor, im.height * a.factor), Image.LANCZOS)

    files = []
    for d in a.dirs:
        for r, _, fs in os.walk(os.path.join(game, d)):
            for f in fs:
                if f.lower().endswith(EXT): files.append(os.path.join(r, f))
    files.sort()
    old = set()
    if os.path.exists(hd):
        lines = open(hd).read().splitlines()
        if int(lines[0]) != a.factor: sys.exit('already processed with another factor: run --restore first')
        old = set(l.strip() for l in lines[1:] if l.strip())
    done = []; todo = []
    for p in files:
        rel = os.path.relpath(p, game).replace('\\', '/'); key = rel.lower()
        if key in old: done.append(key); continue
        bak = os.path.join(orig, rel); os.makedirs(os.path.dirname(bak), exist_ok=True)
        if not os.path.exists(bak): shutil.copy2(p, bak)
        im = Image.open(bak)
        if im.width * im.height > 4000000: continue
        todo.append((p, key, bak))
        if a.limit and len(todo) >= a.limit: break
    print('%d images to do (%d already done)' % (len(todo), len(done)), flush=True)

    def prep(bak):
        im = Image.open(bak); im.load()
        has_a = im.mode in ('RGBA', 'LA', 'PA') or (im.mode == 'P' and 'transparency' in im.info)
        im2 = im.convert('RGBA') if has_a else im.convert('RGB')
        alpha = im2.getchannel('A') if has_a else None
        rgb = im2.convert('RGB')
        if has_a: rgb = bleed(rgb, alpha)
        return rgb, alpha

    def save(p, big, alpha):
        if alpha is not None:
            big = big.convert('RGBA'); big.putalpha(alpha.resize(big.size, Image.LANCZOS))
        if p.lower().endswith(('.jpg', '.jpeg')): big.convert('RGB').save(p, quality=95, subsampling=0)
        else: big.save(p)

    def flush():
        os.makedirs(os.path.dirname(hd), exist_ok=True)
        open(hd, 'w').write('%d\n%s\n' % (a.factor, '\n'.join(done)))

    CH = 60
    for c0 in range(0, len(todo), CH):
        chunk = todo[c0:c0 + CH]; pre = [prep(b) for _, _, b in chunk]
        if eng == 'esrgan': bigs = esrgan_batch(exe, a.model, a.factor, [r for r, _ in pre], batch=CH)
        else: bigs = (up1(r) for r, _ in pre)
        for (p, key, _), (rgb, alpha), big in zip(chunk, pre, bigs):
            save(p, big, alpha); done.append(key)
        flush(); print('%d/%d' % (min(c0 + CH, len(todo)), len(todo)), flush=True)
    flush()
    print('done: %d images -> %s' % (len(done), hd))

if __name__ == '__main__': main()
