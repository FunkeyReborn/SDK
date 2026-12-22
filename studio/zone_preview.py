import fkenv  # puts FunkeyReborn/core on sys.path
import sys, re, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_zone import *
from PIL import Image, ImageDraw, ImageFont
def preview(xml, tiles, out, scale=0.25):
    M = Image.new('RGB', (5000, 3670))
    for i in range(10):
        for j in range(10):
            p = os.path.join(tiles, '%d_%d.jpg' % (i, j))
            if os.path.exists(p): M.paste(Image.open(p), (j * 500, i * 367))
    d = ImageDraw.Draw(M, 'RGBA')
    try: f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
    except Exception: f = None
    for o in re.findall(r'<object [^>]*/>', xml):
        a = attrs(o)
        if not a.get('width'): continue
        r = rect_of(a, float(a['x']), float(a['y']))
        col = {'mart': (60, 140, 255), 'portal': (230, 60, 230), 'game-room': (60, 220, 90), 'station': (255, 200, 0)}.get(a['type'], (255, 255, 255))
        d.rectangle([r[0], r[1], r[0] + r[2], r[1] + r[3]], outline=col + (255,), width=6, fill=col + (60,))
        d.text((r[0] + 8, r[1] + 6), a['url'].replace('.swf', '')[:22], fill=(255, 255, 255, 255), font=f, stroke_width=3, stroke_fill=(0, 0, 0))
    M.resize((int(5000 * scale), int(3670 * scale))).save(out, quality=85)
if __name__ == '__main__':
    preview(open(sys.argv[1], encoding='latin1').read(), sys.argv[2], sys.argv[3])
