"""Build the extra world "Ashen Hollow" (zone id: ashen) on top of the Magma Gorge map.

    py tools\\make_ashen.py <Game folder> [--out <folder>] [--seed N]

Magma Gorge's floor is reused, its decor is thrown away, and the world is re-furnished: first with
the lava assets that ship in zones\\ but are referenced by NO zone of the original game (cemetery,
houses, mountains, trees - leftovers of the development), then with the normal lava decor so the map
is full. Portals, game rooms, marts, the cleaning station, fossils and Funkeys are kept.
Writes data\\system\\ashen.rdf and adds the zone to data\\system\\zones.rdf (backup: zones.rdf.bak).
"""
import re, os, sys, math, random, argparse, struct, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rdf
import make_zone as mz

UNUSED = [  # file, how many, role
    ('lava_cemetery_1.png', 3, 'yard'), ('lava_cemetery_3.png', 3, 'yard'),
    ('lava_home_10_1.png', 2, 'home'), ('lava_home_10_3.png', 2, 'home'), ('lava_home_11.png', 3, 'home'),
    ('lava_home_5.png', 3, 'home'), ('lava_home_6.png', 3, 'home'), ('lava_home_8_1.png', 2, 'home'),
    ('lava_home_8_3.png', 2, 'home'),
    ('lava_mountain_1.png', 3, 'big'), ('lava_mountain_3.png', 3, 'big'), ('lava_mountain_4.png', 4, 'big'),
    ('lava_tree_5.png', 14, 'tree'), ('lava_tree_7.png', 14, 'tree'),
]

def swf_size(path):
    d = open(path, 'rb').read()
    body = d[8:]
    if d[:3] == b'CWS': body = zlib.decompress(body)
    elif d[:3] != b'FWS': return None
    nb = body[0] >> 3
    bits = ''.join(format(b, '08b') for b in body[:1 + (nb * 4 + 7) // 8 + 1])[5:]
    v = [int(bits[i * nb:(i + 1) * nb], 2) for i in range(4)]
    return (v[1] - v[0]) // 20, (v[3] - v[2]) // 20

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('game'); ap.add_argument('--out'); ap.add_argument('--seed', type=int, default=7)
    a = ap.parse_args(); game = a.game; out = a.out or game
    rnd = random.Random(a.seed)
    t = rdf.decode(open(os.path.join(game, 'data', 'system', 'lava.rdf'), 'rb').read())
    G = mz.Grid(mz.attrs(re.search(r'<grid[^>]*>', t).group(0)))
    lay = mz.attrs(re.search(r'<layout[^>]*>', t).group(0))
    busy = set()
    for p in re.search(r'<busy>(.*?)</busy>', t, re.S).group(1).split(','):
        if ':' in p: x, y = p.split(':'); busy.add((int(x), int(y)))
    objs = [mz.attrs(o) for o in re.findall(r'<object [^>]*/>', t)]
    keep, templ, free = [], [], set()
    for o in objs:
        n = G.node(float(o['x']), float(o['y']))
        cells = {(n[0] + dx, n[1] + dy) for dx, dy in mz.cells_of(o)}
        if o['type'] == 'decor':
            free |= cells; templ.append(o)
        else:
            keep.append(o)
    # cells still needed by the kept objects stay blocked
    for o in keep:
        n = G.node(float(o['x']), float(o['y']))
        free -= {(n[0] + dx, n[1] + dy) for dx, dy in mz.cells_of(o)}
    busy -= free
    gw, gh = float(mz.attrs(re.search(r'<grid[^>]*>', t).group(0))['w']), float(mz.attrs(re.search(r'<grid[^>]*>', t).group(0))['h'])
    def inside(c):
        x, y = G.crd(*c); return G.gx + 80 < x < G.gx + gw - 80 and G.gy + 120 < y < G.gy + gh - 40
    # floor cells that can be reached from the start (flood fill), so nothing is placed on an island
    st = re.search(r'<bitty-start x="(\d+)" y="(\d+)"', t); start = (int(st.group(1)), int(st.group(2)))
    seen, stack = {start}, [start]
    while stack:
        c = stack.pop()
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (c[0] + d[0], c[1] + d[1])
            if q not in seen and q not in busy and inside(q): seen.add(q); stack.append(q)
    walk = sorted(seen)
    print('walkable cells', len(walk))
    # keep a ring around portals / game rooms / start clear
    keepout = [(G.node(float(o['x']), float(o['y'])), 9) for o in keep if o['type'] in ('portal', 'game-room', 'mart', 'cleaning')]
    keepout.append((start, 8))
    for p in re.findall(r'<bot [^>]*>', t):
        b = mz.attrs(p); keepout.append(((int(b['nx']), int(b['ny'])), 3))
    zdir = os.path.join(game, 'zones')
    pool = []
    for f, cnt, role in UNUSED:
        fp = os.path.join(zdir, f)
        if not os.path.isfile(fp): print('missing', f); continue
        sz = swf_size(fp) or (150, 150)
        pool.append((f, cnt, role, sz))
    placed, rects, newbusy = [], [], set()
    targets = [o for o in keep if o['type'] in ('portal', 'game-room', 'mart', 'cleaning')]
    def reach(extra):
        """number of floor cells reachable from the start with the extra blocked cells"""
        seen2, st2 = {start}, [start]
        while st2:
            c = st2.pop()
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (c[0] + d[0], c[1] + d[1])
                if q in seen and q not in seen2 and q not in extra and q not in newbusy: seen2.add(q); st2.append(q)
        return seen2
    base_reach = len(reach(set()))
    tnodes = [G.node(float(o['x']), float(o['y'])) for o in targets]
    def tryplace(url, name, w, h, role, tries=1500, near=None):
        cand = walk if near is None else [c for c in walk if abs(c[0] - near[0][0]) + abs(c[1] - near[0][1]) <= near[1]]
        if not cand: return None
        for _ in range(tries):
            c = rnd.choice(cand)
            if any(abs(c[0] - k[0]) + abs(c[1] - k[1]) < r for k, r in keepout): continue
            x, y = G.crd(*c); x = round(x, 1); y = round(y, 1)
            ox, oy = -w / 2, -h + 10
            rc = (x + ox, y + oy, x + ox + w, y + oy + h)
            pad = {'big': -w * .3, 'home': 24, 'yard': 20, 'tree': 6, 'stone': 4}.get(role, 6)
            if any(not (rc[2] + pad < r[0] or rc[0] - pad > r[2] or rc[3] + pad < r[1] or rc[1] - pad > r[3]) for r in rects): continue
            rad = 0 if role in ('tree', 'stone') else max(1, int(w // 130))
            cells = {(c[0] + dx, c[1] + dy) for dx in range(-rad, rad + 1) for dy in range(-rad, rad + 1)}
            if cells & busy or cells & newbusy: continue
            if role in ('home', 'yard', 'big'):
                r2 = reach(cells)
                if len(r2) < len(reach(set())) - len(cells) - 60 or any(n not in r2 and (n in seen) for n in tnodes): continue
            rects.append(rc + (role,)); newbusy.update(cells)
            placed.append({'height': str(h), 'width': str(w), 'type': 'decor', 'url': url, 'name': name, 'kind': '', 'enabled': '1',
                           'x': str(x), 'y': str(y), 'offsetx': str(int(ox)), 'offsety': str(int(oy)),
                           'busy': ','.join('%d:%d' % (u - c[0], v - c[1]) for u, v in sorted(cells))})
            return c
        return None
    # districts: a graveyard, a village, a few mountains; everything else is scattered
    by = {r: [p for p in pool if p[2] == r] for r in ('yard', 'home', 'big', 'tree')}
    def district(role, radius, want_names=None):
        centre = None
        for _ in range(200):
            c = rnd.choice(walk)
            if any(abs(c[0] - k[0]) + abs(c[1] - k[1]) < r + 4 for k, r in keepout): continue
            if sum(1 for q in walk if abs(q[0] - c[0]) + abs(q[1] - c[1]) <= radius) > radius * radius * 1.1: centre = c; break
        return centre
    log = {}
    for role, radius in (('big', 999), ('yard', 14), ('home', 20)):
        centre = district(role, radius) if radius < 900 else None
        for f, cnt, _, sz in by[role]:
            k = 0
            for i in range(cnt):
                nm = os.path.splitext(f)[0].replace('lava_', '')
                if role == 'big' and k >= 2: break
                if tryplace(f, nm, sz[0], sz[1], role, near=(centre, radius) if centre else None) or (centre and tryplace(f, nm, sz[0], sz[1], role)): k += 1
            log[f] = k
    for f, k in log.items(): print('%-24s %d' % (f, k))
    for f, cnt, _, sz in by['tree']:
        k = sum(1 for i in range(cnt) if tryplace(f, os.path.splitext(f)[0].replace('lava_', ''), sz[0], sz[1], 'tree'))
        print('%-24s %d/%d' % (f, k, cnt))
    # small regular decor of the original map (stones, trees, vents) to finish the floor
    fill = [o for o in templ if 0 < float(o.get('width', 0) or 0) <= 260 and 'cemetery' not in o['url'] and 'gameroom' not in o['url']]
    rnd.shuffle(fill)
    for i in range(70):
        o = fill[i % len(fill)]
        w, h = int(float(o['width'])), int(float(o['height']))
        if tryplace(o['url'], o['name'], w, h, 'stone', 200):
            placed[-1]['offsetx'], placed[-1]['offsety'] = o['offsetx'], o['offsety']
    print('placed', len(placed))
    busy |= newbusy
    for o in keep:
        n = G.node(float(o['x']), float(o['y']))
        busy |= {(n[0] + dx, n[1] + dy) for dx, dy in mz.cells_of(o)}
    # ---- write the zone
    def tag(attrs, order_keys=None): return ' '.join('%s="%s"' % (k, v) for k, v in attrs.items())
    head = t[:t.index('<layout')]
    head = head.replace('id="lava" name="Lava Zone"', 'id="ashen" name="Ashen Hollow"')
    bz = '\n'.join(o for o in [''])  # placeholder to keep the layout readable
    lay_xml = re.search(r'<layout.*?<objects>', t, re.S).group(0)
    lay_xml = re.sub(r'<busy>.*?</busy>', '<busy>' + ','.join('%d:%d' % c for c in sorted(busy)) + '</busy>', lay_xml, flags=re.S)
    xml = head + lay_xml + '\n' + '\n'.join('<object ' + tag(o) + '/>' for o in keep + placed) + '\n</objects>\n</zone>'
    open(os.path.join(out, 'data', 'system', 'ashen.rdf'), 'wb').write(rdf.encode(xml))
    zp = os.path.join(out, 'data', 'system', 'zones.rdf')
    zt = rdf.decode(open(zp, 'rb').read())
    if 'id="ashen"' not in zt:
        if not os.path.exists(zp + '.bak'): open(zp + '.bak', 'wb').write(open(zp, 'rb').read())
        m = re.search(r'<zone id="lava"[\s\S]*?</zone>', zt)
        ent = re.sub(r'<zone id="lava" name="[^"]*" acr="[^"]*"', '<zone id="ashen" name="Ashen Hollow" acr="AH"', m.group(0))
        zt = re.sub(r'</zones>\s*$', '  ' + ent + '\n</zones>', zt)
        open(zp, 'wb').write(rdf.encode(zt))
    print('ok')

if __name__ == '__main__': main()
