"""Funky Park: a home-made zone for U.B. Funkeys (map tiles, animated rides, NPC booths).

    python make_park.py <gamerooms.xml (decoded)> <out dir> [--preview]

Writes  out/zones/park_map/<row>_<col>.jpg, out/zones/park_*.swf, out/testzone.xml, out/park_preview.jpg
Grid maths are the game's (Zone.swf): cell (nx, ny) centre =
    x = gx + (nx - ny + X) * 25 ,  y = gy + (nx + ny - X + 1) * 12.5      with X = w / 50
"""
import sys, os, re, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import cairocffi as cairo
from PIL import Image, ImageFilter
import park_art as A
from park_art import canvas, pil, ell, lin, rad, hexc, shade, poly

MW, MH = 4000, 2936            # map size (8 x 8 tiles of 500 x 367)
GX, GY, X = 0, 0, MW // 50
CX, CY = 2000, 1430            # park centre
RING = (1250, 640, 95)         # promenade ellipse rx, ry, half width (screen px)

def cell_xy(nx, ny): return GX + (nx - ny + X) * 25, GY + (nx + ny - X + 1) * 12.5
def xy_cell(x, y):
    lx, ly = x - GX, y - GY
    return math.floor((2 * ly + lx) / 50), math.floor((ly - lx / 2) / 25) + X

# ------------------------------------------------------------------ ground masks (numpy, 1 px = 1 map px / 4)
S = 4
yy, xx = np.mgrid[0:MH // S, 0:MW // S].astype(np.float32) * S
rng = np.random.default_rng(7)
def smooth_noise(scale, amp, seed):
    r = np.random.default_rng(seed).standard_normal((MH // S // scale + 2, MW // S // scale + 2)).astype(np.float32)
    im = Image.fromarray(((r - r.min()) / (r.max() - r.min()) * 255).astype(np.uint8)).resize((MW // S, MH // S), Image.BICUBIC)
    return (np.asarray(im).astype(np.float32) / 255 - 0.5) * 2 * amp
def iso_ell(cx, cy, rx, ry): return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
island = iso_ell(CX, CY + 40, 1880, 1300) + smooth_noise(6, 0.10, 1) < 1.0
sand = iso_ell(CX, CY + 40, 1880, 1300) + smooth_noise(6, 0.10, 1) < 0.93
ring_d = np.sqrt(iso_ell(CX, CY, RING[0], RING[1]))
paths = np.abs(ring_d - 1) * RING[0] < RING[2]
plaza = iso_ell(CX, CY, 420, 210) < 1
avenue = (np.abs(xx - CX) < 115) & (yy > CY) & (yy < 2560)
gate_plaza = iso_ell(CX, 2470, 430, 190) < 1
spokes = np.zeros_like(paths)
for ang in (20, 160, 200, 340):              # four diagonal alleys centre -> ring
    a = math.radians(ang); ex, ey = CX + RING[0] * math.cos(a), CY + RING[1] * math.sin(a)
    t = np.clip(((xx - CX) * (ex - CX) + (yy - CY) * (ey - CY)) / ((ex - CX) ** 2 + (ey - CY) ** 2), 0, 1)
    d = np.hypot(xx - (CX + t * (ex - CX)), yy - (CY + t * (ey - CY)))
    spokes |= d < 70
walk_paths = (paths | plaza | avenue | gate_plaza | spokes) & sand

# ------------------------------------------------------------------ painting the map
def render_map():
    s, c = canvas(MW, MH)
    c.set_source(lin(c, 0, 0, 0, MH, [(0, 0x1FB6D6), (1, 0x168FC0)])); c.paint()
    rnd = random.Random(3)
    for _ in range(420):   # little waves
        x, y = rnd.uniform(0, MW), rnd.uniform(0, MH); w = rnd.uniform(20, 60)
        c.move_to(x, y); c.curve_to(x + w / 3, y - 6, x + 2 * w / 3, y - 6, x + w, y); c.set_source_rgba(1, 1, 1, 0.35); c.set_line_width(3); c.stroke()
    img = pil(s)
    def layer(mask, rgb, blur=1.5, alpha=255):
        m = Image.fromarray((mask * 255).astype(np.uint8)).resize((MW, MH), Image.BILINEAR).filter(ImageFilter.GaussianBlur(blur))
        if alpha < 255: m = m.point(lambda v: v * alpha // 255)
        col = Image.new('RGBA', (MW, MH), rgb + (255,)); col.putalpha(m); img.alpha_composite(col)
    # foam + sand + grass
    layer(island, (240, 252, 255), 10)
    layer(island, (238, 214, 160), 3)
    grass = sand & ~walk_paths
    g = np.asarray(Image.new('RGB', (MW // S, MH // S))).astype(np.float32)
    n1 = smooth_noise(10, 1, 11); n2 = smooth_noise(3, 1, 12)
    stripes = (np.sin((xx * 0.5 + yy) / 38) > 0).astype(np.float32)
    base = np.array([86, 186, 78], np.float32)
    gr = base[None, None, :] * (1 + 0.10 * n1[..., None] + 0.05 * n2[..., None] + 0.05 * stripes[..., None])
    grass_img = Image.fromarray(np.clip(gr, 0, 255).astype(np.uint8)).resize((MW, MH), Image.BILINEAR).convert('RGBA')
    gm = Image.fromarray((sand * 255).astype(np.uint8)).resize((MW, MH), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2.5))
    grass_img.putalpha(gm); img.alpha_composite(grass_img)
    # pavement with an iso tile pattern
    s, c = canvas(MW, MH)
    c.set_source_rgba(*hexc(0xF1DFB5)); c.paint()
    c.set_source_rgba(0.62, 0.48, 0.32, 0.35); c.set_line_width(2)
    for k in range(-200, 260):
        c.move_to(k * 50 - 4000, -1000); c.line_to(k * 50 + 4000, 3000); c.stroke()     # slope +0.5
        c.move_to(k * 50 + 4000, -1000); c.line_to(k * 50 - 4000, 3000); c.stroke()     # slope -0.5
    # mosaic rings on the plazas
    for (px, py, rx, ry) in ((CX, CY, 420, 210), (CX, 2470, 430, 190)):
        for i, col in enumerate((0xE8413C, 0xFFC93C, 0x3FA7F5, 0x8E5CF7, 0xFFC93C)):
            ell(c, px, py, rx * (0.92 - i * 0.16), ry * (0.92 - i * 0.16)); c.set_source_rgba(*hexc(col, 0.55)); c.set_line_width(14); c.stroke()
    pave = pil(s)
    pm = Image.fromarray((walk_paths * 255).astype(np.uint8)).resize((MW, MH), Image.BILINEAR)
    edge = pm.filter(ImageFilter.GaussianBlur(5))
    curb = Image.new('RGBA', (MW, MH), (150, 110, 70, 255)); curb.putalpha(edge.point(lambda v: 255 if 20 < v < 235 else 0).filter(ImageFilter.GaussianBlur(1.5)))
    img.alpha_composite(curb)
    pave.putalpha(pm.filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: 255 if v > 150 else v))
    img.alpha_composite(pave)
    # flower beds on the grass
    s, c = canvas(MW, MH); rnd = random.Random(9)
    for _ in range(60):
        x, y = rnd.uniform(200, MW - 200), rnd.uniform(200, MH - 200)
        i, j = int(y / S), int(x / S)
        if not grass[min(i, grass.shape[0] - 1), min(j, grass.shape[1] - 1)]: continue
        r = rnd.uniform(40, 80)
        ell(c, x, y, r, r / 2); c.set_source_rgba(*hexc(0x6B4A2A, 0.9)); c.fill()
        for _ in range(int(r)):
            a = rnd.uniform(0, 2 * math.pi); d = rnd.uniform(0, 0.85)
            ell(c, x + r * d * math.cos(a), y + r / 2 * d * math.sin(a), 4.5, 3.5)
            c.set_source_rgba(*hexc([0xFF6FB1, 0xFFC93C, 0xFFFFFF, 0xE8413C, 0x8E5CF7][rnd.randrange(5)])); c.fill()
    img.alpha_composite(pil(s))
    return img.convert('RGB')

# ------------------------------------------------------------------ objects
def rooms(gamerooms_xml):
    x = open(gamerooms_xml, encoding='latin1').read(); out = []
    for m in re.finditer(r'<gameroom ([^>]*)>', x):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', m.group(1)))
        rid = a['id']
        if rid in ('station', 'slide', 'labs', 'henchman', 'native', 'battle'): continue
        name = a.get('name') or rid.capitalize()
        name = re.sub(r' Room$', '', name).replace("Cannonball Taylor's Player's Lounge", "Cannonball Lounge")
        out.append((rid, name))
    return out

RIDES = [  # file, builder, kind (game room), name, anchor position on the map
    ('park_ferris', A.ferris, 'star', 'Grande Roue', (CX, 610)),
    ('park_carousel', A.carousel, 'panda', 'Carrousel', (CX + 760, 1360)),
    ('park_coaster', A.coaster, 'racer1', 'Super Coaster', (CX - 820, 1330)),
    ('park_drop', A.droptower, 'captain', 'Chute Libre', (CX + 1330, 760)),
    ('park_pirate', A.pirate, 'nibble', 'Bateau Pirate', (CX - 560, 1800)),
    ('park_teacups', A.teacups, 'flower', 'Tasses', (CX + 560, 1800)),
]

def footprint_cells(anchor, ell_c, ell_r):
    """cells whose centre is inside an ellipse given relative to the anchor"""
    ax, ay = anchor; ex, ey = ax + ell_c[0], ay + ell_c[1]; rx, ry = ell_r
    n0 = xy_cell(ex, ey); out = []
    for a in range(-20, 21):
        for b in range(-20, 21):
            x, y = cell_xy(n0[0] + a, n0[1] + b)
            if ((x - ex) / rx) ** 2 + ((y - ey) / ry) ** 2 <= 1: out.append((n0[0] + a, n0[1] + b))
    return out

FOOT = {  # ellipse (centre offset from anchor, radii) blocking the walk
    'park_ferris': ((0, 0), (175, 50)), 'park_carousel': ((0, -10), (185, 52)), 'park_coaster': ((0, -105), (330, 120)),
    'park_drop': ((0, -6), (92, 28)), 'park_pirate': ((0, -10), (205, 48)), 'park_teacups': ((0, -20), (188, 54)),
    'park_fountain': ((0, -6), (132, 40)), 'booth': ((10, -20), (70, 34)), 'tree': ((0, 0), (40, 18)),
    'lamp': ((0, 0), (14, 8)), 'balloons': ((0, 0), (30, 14)),
}

def build(gamerooms_xml, out, preview=False):
    os.makedirs(os.path.join(out, 'zones', 'park_map'), exist_ok=True)
    objs = []       # dicts: file, movie, meta, type, kind, name, pos
    def add(file, mv, meta, typ, kind, name, pos, foot):
        objs.append(dict(file=file, mv=mv, meta=meta, type=typ, kind=kind, name=name, pos=pos, foot=foot))
    for f, fn, kind, name, pos in RIDES:
        mv, meta = fn(); add(f, mv, meta, 'game-room', kind, name, pos, FOOT[f])
    mv, meta = A.fountain(); add('park_fountain', mv, meta, 'decor', '', 'Fontaine', (CX, CY + 20), FOOT['park_fountain'])
    mv, meta = A.entrance(); add('park_entrance', mv, meta, 'decor', '', 'Entree', (CX, 2390), None)
    # booths: one per NPC room, along both edges of the promenade ring
    taken = [ellipse_box(o) for o in objs if o['foot']]
    rm = rooms(gamerooms_xml); rides = {k for _, _, k, _, _ in RIDES}
    rm = [r for r in rm if r[0] not in rides]
    slots = []
    for side, k, ph in ((1.0 + 150 / RING[0], 64, 0), (1.0 - 150 / RING[0], 44, 0.5), (1.0 + 380 / RING[0], 72, 0.25)):
        for i in range(k):
            a = 2 * math.pi * (i + ph) / k
            slots.append((CX + RING[0] * side * math.cos(a), CY + RING[1] * side * math.sin(a) + 40))
    slots.sort(key=lambda p: (abs(p[0] - CX) < 200 and p[1] > CY))  # avenue slots last
    cols = [(A.RED, 0xFFFFFF), (A.BLU, 0xFFFFFF), (A.PUR, A.YEL), (A.GRN, 0xFFFFFF), (A.ORA, A.CRE), (A.PNK, 0xFFFFFF), (A.TEA, A.CRE), (A.YEL, A.RED)]
    bi = 0
    for (x, y) in slots:
        if bi >= len(rm): break
        box = (x - 72, y - 150, 150, 160)
        if any(overlap(box, t) for t in taken): continue
        if abs(x - CX) < 200 and y > CY: continue          # keep the avenue free
        i, j = int(y / S), int(x / S)
        if not (0 <= i < sand.shape[0] and 0 <= j < sand.shape[1]) or not sand[i, j] or not sand[min(i + 6, sand.shape[0] - 1), j]: continue
        rid, name = rm[bi]; c1, c2 = cols[bi % len(cols)]
        mv, meta = A.booth(name, c1, c2)
        add('park_booth_%s' % rid, mv, meta, 'game-room', rid, name, (x, y), FOOT['booth'])
        taken.append(box); bi += 1
    left = rm[bi:]
    # snack stands = shops (marts)
    for (label, mart, x, y) in (('Glaces', 35, CX - 330, 2500), ('Barbe a papa', 46, CX + 330, 2500), ('Souvenirs', 63, CX - 520, 2330)):
        box = (x - 85, y - 190, 170, 200)
        mv, meta = A.booth(label, A.PNK, 0xFFFFFF); add('park_stand_%d' % mart, mv, meta, 'mart', str(mart), label, (x, y), FOOT['booth']); taken.append(box)
    # lamps along the avenue, balloons, trees on the grass
    for y in range(1700, 2400, 140):
        for x in (CX - 140, CX + 140):
            mv, meta = A.lamp(); add('park_lamp', mv, meta, 'decor', '', 'Lampadaire', (x, y), FOOT['lamp'])
    for (x, y) in ((CX - 200, 1700), (CX + 560, 2330)):
        mv, meta = A.balloons(); add('park_balloons', mv, meta, 'decor', '', 'Ballons', (x, y), FOOT['balloons']); taken.append((x - 75, y - 236, 150, 250))
    rnd = random.Random(5); trees = 0
    for _ in range(4000):
        if trees >= 46: break
        x, y = rnd.uniform(250, MW - 250), rnd.uniform(400, MH - 150)
        i, j = int(y / S), int(x / S)
        if not (sand[i, j] and not walk_paths[i, j]): continue
        # keep off the paths around the foot too
        if walk_paths[max(0, i - 12):i + 4, max(0, j - 14):j + 14].any(): continue
        box = (x - 85, y - 208, 170, 220)
        if any(overlap(box, t, 0) for t in taken): continue
        seed = trees % 3
        mv, meta = A.tree(seed); add('park_tree%d' % seed, mv, meta, 'decor', '', 'Arbre', (x, y), FOOT['tree']); taken.append(box); trees += 1
    # ---- grid: water, edges, objects
    busy = set()
    for nx in range(-10, 200):
        for ny in range(-10, 330):
            x, y = cell_xy(nx, ny)
            if 0 <= x < MW and 0 <= y < MH:
                if not sand[int(y / S), int(x / S)]: busy.add((nx, ny))
    for o in objs:
        if o['foot']: o['cells'] = footprint_cells(o['pos'], *o['foot']); busy.update(o['cells'])
        else: o['cells'] = []
    # entrance: the two pillars only
    for dx in (-210, 210):
        busy.update(footprint_cells((CX + dx, 2390), (0, 0), (40, 20)))
    # ---- write assets (one swf per distinct file)
    done = {}
    for o in objs:
        if o['file'] not in done:
            open(os.path.join(out, 'zones', o['file'] + '.swf'), 'wb').write(o['mv'].swf())
            done[o['file']] = o['mv']
    # ---- zone xml
    start = xy_cell(CX, 2250)
    bots = []
    rnd = random.Random(2)
    funkeys = ['00000047', '0000004A', '000000CB', '000000AA', '000000B7', '000000CD', '000000AB', '000000C5', '000000FC', '000000FD', '00000104', '00000105', '00000102', '00000124']
    tries = 0
    while len(bots) < 22 and tries < 5000:
        tries += 1
        x, y = rnd.uniform(300, MW - 300), rnd.uniform(500, MH - 300)
        if not walk_paths[int(y / S), int(x / S)]: continue
        n = xy_cell(x, y)
        if n in busy or abs(n[0] - start[0]) + abs(n[1] - start[1]) < 8: continue
        bots.append('<bot id="%s" nx="%d" ny="%d" walk="0"/>' % (funkeys[len(bots) % len(funkeys)], n[0], n[1]))
    wiz = [xy_cell(CX - 250, CY + 60), xy_cell(CX + 250, CY + 60), xy_cell(CX, CY - 150)]
    area = (xy_cell(CX - 400, CY), xy_cell(CX + 400, CY))
    objs_xml = []
    for o in objs:
        ax, ay = o['meta']['anchor']; mv = o['mv']; x, y = o['pos']
        objs_xml.append('<object kind_1="" height="%d" width="%d" type="%s" url="%s.swf" name="%s" kind="%s" enabled="1" x="%g" y="%g" offsetx="%d" offsety="%d" busy="0:0"/>'
                        % (mv.h, mv.w, o['type'], o['file'], o['name'].replace('"', '').replace('&', 'and'), o['kind'], round(x, 1), round(y, 1), -ax, -ay))
    zone = ('<zone id="testzone" name="Funky Park" url="Zone.swf" version="5.0.01"><ms id="1"/>'
            '<bitty-start x="%d" y="%d"/>' % start +
            '<wizard id="40000777" state="walk" start="%s" area="%d:%d,%d:%d"/>' % (','.join('%d:%d' % w for w in wiz), area[0][0], area[0][1], area[1][0], area[1][1]) +
            '<talisman location=""/><bots>' + ''.join(bots) + '</bots>'
            '<layout id="0" iconurl="" url="layout_city.swf" path="park_map/" h="%d" w="%d" tw="500" th="367" vw="1500" vh="1101"><doors/>' % (MH, MW) +
            '<grid layer="0" y="%d" x="%d" nh="25" nw="50" h="%d" w="%d"><busy>%s</busy></grid></layout>' % (GY, GX, MH, MW, ','.join('%d:%d' % c for c in sorted(busy))) +
            '<objects>' + ''.join(objs_xml) + '</objects></zone>')
    open(os.path.join(out, 'testzone.xml'), 'w', encoding='latin1').write(zone)
    # ---- map tiles
    mp = render_map()
    for i in range(MH // 367):
        for j in range(MW // 500):
            mp.crop((j * 500, i * 367, j * 500 + 500, i * 367 + 367)).save(os.path.join(out, 'zones', 'park_map', '%d_%d.jpg' % (i, j)), quality=88)
    report = {'objects': len(objs), 'booths': bi, 'rooms_without_booth': [r[1] for r in left], 'trees': trees, 'bots': len(bots), 'busy': len(busy),
              'start': start, 'files': sorted(done)}
    json.dump(report, open(os.path.join(out, 'park_report.json'), 'w'), indent=1)
    if preview:
        pv = mp.convert('RGBA')
        for o in sorted(objs, key=lambda o: o['pos'][1]):
            ax, ay = o['meta']['anchor']; fr = o['mv'].render(len(o['mv'].frames) // 3)
            pv.alpha_composite(fr, (int(o['pos'][0] - ax), int(o['pos'][1] - ay)) if o['pos'][0] - ax >= 0 and o['pos'][1] - ay >= 0 else (max(0, int(o['pos'][0] - ax)), max(0, int(o['pos'][1] - ay))))
        pv.convert('RGB').save(os.path.join(out, 'park_preview_full.jpg'), quality=85)
        pv.convert('RGB').resize((MW // 3, MH // 3), Image.LANCZOS).save(os.path.join(out, 'park_preview.jpg'), quality=88)
        # walkability overlay
        ov = mp.convert('RGBA').resize((MW // 4, MH // 4)); d = Image.new('RGBA', ov.size); from PIL import ImageDraw; dr = ImageDraw.Draw(d)
        for (nx, ny) in busy:
            x, y = cell_xy(nx, ny); x /= 4; y /= 4
            dr.polygon([(x - 6.25, y), (x, y - 3.1), (x + 6.25, y), (x, y + 3.1)], fill=(255, 0, 0, 110))
        ov.alpha_composite(d); ov.convert('RGB').save(os.path.join(out, 'park_busy.jpg'), quality=85)
    return report

def ellipse_box(o):
    (ox, oy), (rx, ry) = o['foot']; x, y = o['pos']; ax, ay = o['meta']['anchor']
    return (x - ax, y - ay, o['mv'].w, o['mv'].h)

def overlap(a, b, pad=8):
    return not (a[0] + a[2] - pad <= b[0] or b[0] + b[2] - pad <= a[0] or a[1] + a[3] - pad <= b[1] or b[1] + b[3] - pad <= a[1])

if __name__ == '__main__':
    print(json.dumps(build(sys.argv[1], sys.argv[2], '--preview' in sys.argv), indent=1))
