"""Logic behind `fk.py check / pack / install / serve / test` (no game needed except for `install` + build).

A mod is a folder:
    <id>/mod.json            id, name, version (1.2.3), api, description, requires
    <id>/<id>.as             the mod (mini ActionScript 2, see the SDK docs)
    <id>/content.json        optional: promo codes without code (see docs/09-content.md)
    <id>/server/*.py         optional: server plugins for FunkeyServer (see docs/08-server-plugins.md)
"""
import glob, io, json, os, re, shutil, socket, subprocess, sys, tempfile, time, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SDK = os.path.dirname(HERE)
ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$')
MODS_ZIP = 'https://github.com/FunkeyReborn/Mods/archive/refs/heads/main.zip'


# ------------------------------------------------------------------ finding things
def find_core(game=None):
    cands = [os.environ.get('FK_CORE', '')]
    if game: cands.append(os.path.join(game, 'FunkeyReborn', 'core'))
    cands += [os.path.join(SDK, '..', 'FunkeyReborn', 'core'), os.path.join(SDK, 'FunkeyReborn', 'core'), os.path.join(SDK, '..', '..', 'FunkeyReborn', 'core')]
    for c in cands:
        if c and os.path.exists(os.path.join(c, 'modc.py')): return os.path.abspath(c)
    return None


def find_server(game=None, hint=None):
    if hint: return os.path.abspath(hint) if os.path.exists(os.path.join(hint, 'funkeyserver.py')) else None     # an explicit --server must be right
    cands = [os.environ.get('FK_SERVER', ''), os.path.join(SDK, '..', 'FunkeyServer'), os.path.join(SDK, 'FunkeyServer'), os.path.join(SDK, '..', '..', 'FunkeyServer')]
    if game: cands += [os.path.join(game, 'FunkeyServer'), os.path.join(game, 'FunkeyReborn', 'server')]
    for c in cands:
        if c and os.path.exists(os.path.join(c, 'funkeyserver.py')): return os.path.abspath(c)
    return None


def _load_core(core):
    if core not in sys.path: sys.path.insert(0, core)
    import modc, swfcheck, content          # noqa: E401
    return modc, swfcheck, content


def _placeholders(core):
    rd = lambda n: open(os.path.join(core, 'src', n), encoding='utf-8').read().strip()
    return {'@IDS@': rd('item_ids.txt'), '@FUNKEYS@': rd('funkey_ids.txt'), '@FKG@': rd('funkey_groups.txt'),
            '@ZACC@': rd('zone_access.txt'), '@MARTS@': rd('marts.txt'), '@I18N@': rd('i18n.txt')}


def _api_names(core):
    names = set()
    for f in glob.glob(os.path.join(core, 'src', '*.as')) + glob.glob(os.path.join(core, '..', 'mods', '*.as')):
        names |= set(re.findall(r'ModAPI\.([A-Za-z_]\w*)\s*=', open(f, encoding='utf-8').read()))
    return names


# ------------------------------------------------------------------ check
class Report:
    def __init__(self): self.errors = []; self.warnings = []; self.notes = []
    def err(self, m): self.errors.append(m)
    def warn(self, m): self.warnings.append(m)
    def ok(self, m): self.notes.append(m)


def check_mod(folder, core, strict=False):
    """validate a mod folder; returns a Report (errors make `fk.py check` fail)"""
    r = Report(); folder = os.path.abspath(folder)
    mid = os.path.basename(folder)
    if not os.path.isdir(folder): r.err('not a folder: ' + folder); return r
    modc, swfcheck, content = _load_core(core)

    # mod.json
    info = None; mj = os.path.join(folder, 'mod.json')
    if not os.path.exists(mj): r.err('mod.json is missing (py fk.py new <id> creates one)')
    else:
        try: info = json.load(open(mj, encoding='utf-8'))
        except ValueError as e: r.err('mod.json is not valid JSON: %s' % e)
    if isinstance(info, dict):
        for k in ('id', 'name', 'version', 'api'):
            if k not in info: r.err('mod.json: "%s" is missing' % k)
        if info.get('id') and info['id'] != mid: r.err('mod.json: id "%s" must match the folder name "%s"' % (info['id'], mid))
        if info.get('id') and not ID_RE.match(str(info['id'])): r.err('mod.json: id may only use letters, digits, - and _')
        if 'version' in info and not re.fullmatch(r'\d+\.\d+\.\d+', str(info['version'])): r.err('mod.json: version must look like 1.2.3')
        if 'api' in info and (not isinstance(info['api'], int) or isinstance(info['api'], bool)): r.err('mod.json: "api" must be an integer')
        if 'requires' in info and not (isinstance(info['requires'], list) and all(isinstance(x, str) for x in info['requires'])):
            r.err('mod.json: "requires" must be a list of strings')
        if not info.get('description'): r.warn('mod.json: add a short "description"')
        if not r.errors: r.ok('mod.json')
    elif info is not None: r.err('mod.json must be a JSON object')
    if not ID_RE.match(mid): r.err('folder name "%s": letters, digits, - and _ only' % mid)

    # source
    src = os.path.join(folder, mid + '.as')
    if not os.path.exists(src): r.err('%s.as is missing' % mid); code = None
    else:
        raw = open(src, 'rb').read()
        if raw.startswith(b'\xef\xbb\xbf'): r.err('%s.as starts with a BOM: save it as UTF-8 without BOM' % mid)
        code = raw.decode('utf-8', 'replace')
    if code is not None:
        full = code
        for k, v in _placeholders(core).items(): full = full.replace(k, v)
        cj = os.path.join(folder, 'content.json'); data = None
        if os.path.exists(cj):
            try: data = content.load(cj)
            except ValueError as e: r.err('content.json is not valid JSON: %s' % e)
            if data is not None:
                bad = content.validate(data)
                for b in bad: r.err('content.json: ' + b)
                if not bad:
                    full += content.to_as(data); r.ok('content.json (%d code(s))' % len(data.get('codes', [])))
        try:
            swf = modc.make_swf(modc.compile_source(full))
            r.ok('compiles (%d bytes)' % len(swf))
            tmp = tempfile.mkdtemp()
            try:
                p = os.path.join(tmp, 'x.swf'); open(p, 'wb').write(swf)
                res = swfcheck.check(p); probs = res.get('problems', []) if isinstance(res, dict) else res
                for x in probs: r.err('swf: %s' % x)
                if not probs: r.ok('swf is valid')
            finally: shutil.rmtree(tmp, ignore_errors=True)
        except Exception as e:
            r.err('does not compile: %s: %s' % (type(e).__name__, e))
        m = re.search(r'ModAPI\.register\(\{\s*name:\s*"([^"]+)"\s*,\s*version:\s*"([^"]+)"', code)
        if not m: r.warn('no ModAPI.register({ name: "...", version: "..." }) call: the mod will not show in the mod list')
        else:
            if m.group(1) != mid: r.err('ModAPI.register name "%s" must equal the mod id "%s"' % (m.group(1), mid))
            if isinstance(info, dict) and info.get('version') and m.group(2) != info['version']:
                r.err('registered version %s differs from mod.json version %s' % (m.group(2), info['version']))
        mine = set(re.findall(r'ModAPI\.([A-Za-z_]\w*)\s*=', code))
        unknown = sorted(set(re.findall(r'ModAPI\.([A-Za-z_]\w*)', code)) - _api_names(core) - mine)
        for u in unknown:
            (r.err if strict else r.warn)('ModAPI.%s is not in the core (typo? fine if a mod you require provides it)' % u)
    if not os.path.exists(os.path.join(folder, 'README.md')): r.warn('add a README.md (what the mod does, how to use it)')

    # server plugins
    sd = os.path.join(folder, 'server')
    if os.path.isdir(sd):
        for f in sorted(glob.glob(os.path.join(sd, '*.py'))):
            try: compile(open(f, encoding='utf-8').read(), f, 'exec')
            except SyntaxError as e: r.err('server/%s: %s (line %s)' % (os.path.basename(f), e.msg, e.lineno))
        if not [x for x in r.errors if x.startswith('server/')]: r.ok('server plugins: syntax ok')
    return r


# ------------------------------------------------------------------ pack
def pack_mod(folder, out_dir):
    """zip <id>-<version>.zip with the mod folder inside; returns the path"""
    folder = os.path.abspath(folder); mid = os.path.basename(folder)
    info = json.load(open(os.path.join(folder, 'mod.json'), encoding='utf-8'))
    out = os.path.join(os.path.abspath(out_dir), '%s-%s.zip' % (mid, info['version']))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    skip_dirs = {'__pycache__', '.git', '.idea', 'node_modules'}
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(folder):
            dirs[:] = sorted(d for d in dirs if d not in skip_dirs)
            for f in sorted(files):
                if f.endswith(('.swf', '.pyc', '.zip')) or f in ('.DS_Store', 'Thumbs.db'): continue
                full = os.path.join(root, f)
                z.write(full, mid + '/' + os.path.relpath(full, folder).replace(os.sep, '/'))
    return out


# ------------------------------------------------------------------ install
def _open_source(src):
    """-> (zipfile or folder path).  src: folder, .zip file, http(s) URL of a zip, or None = the official Mods repository"""
    if src is None: src = MODS_ZIP
    if src.startswith(('http://', 'https://')):
        with urllib.request.urlopen(src, timeout=60) as resp: data = resp.read()
        return zipfile.ZipFile(io.BytesIO(data))
    if os.path.isdir(src): return os.path.abspath(src)
    if os.path.isfile(src) and src.lower().endswith('.zip'): return zipfile.ZipFile(src)
    raise ValueError('source not found: %s' % src)


def _mod_roots_in_zip(z):
    """folders of the zip that hold a mod.json -> {id: prefix}"""
    out = {}
    for n in z.namelist():
        if n.endswith('/mod.json') or n == 'mod.json':
            prefix = n[:-len('mod.json')]
            try: mid = json.loads(z.read(n).decode('utf-8')).get('id')
            except ValueError: continue
            if mid: out[mid] = prefix
    return out


def is_pack(what):
    """a pack of the Studio: content.json without mod.json (folder or .zip)"""
    if os.path.isdir(what): return os.path.exists(os.path.join(what, 'content.json')) and not os.path.exists(os.path.join(what, 'mod.json'))
    if not (os.path.isfile(what) and what.lower().endswith('.zip')): return False
    with zipfile.ZipFile(what) as z: n = [x.split('/', 1)[-1] if x.count('/') == 1 else x for x in z.namelist()]
    return 'content.json' in n and 'mod.json' not in n

def install_mod(what, dest_mods_dir, source=None):
    """install a mod into dest_mods_dir/<id>.  what = mod id (looked up in `source`), a mod folder or a .zip.  Returns the id."""
    os.makedirs(dest_mods_dir, exist_ok=True)
    if os.path.isdir(what) and os.path.exists(os.path.join(what, 'mod.json')): src, key = os.path.abspath(what), None
    elif os.path.isfile(what) and what.lower().endswith('.zip'): src, key = zipfile.ZipFile(what), None
    else: src, key = _open_source(source), what
    if isinstance(src, str):
        if key is not None:                                                  # a folder holding several mods (a clone of Mods)
            cand = os.path.join(src, key)
            if not os.path.exists(os.path.join(cand, 'mod.json')): raise ValueError('mod "%s" not found in %s' % (key, src))
            src = cand
        mid = json.load(open(os.path.join(src, 'mod.json'), encoding='utf-8')).get('id') or os.path.basename(src)
        _check_id(mid); target = os.path.join(dest_mods_dir, mid)
        if os.path.exists(target): shutil.rmtree(target)
        shutil.copytree(src, target, ignore=shutil.ignore_patterns('__pycache__', '.git', '*.swf', '*.pyc'))
        return mid
    roots = _mod_roots_in_zip(src)
    if key is None:
        if len(roots) != 1: raise ValueError('the zip must hold exactly one mod (found %d)' % len(roots))
        key = next(iter(roots))
    if key not in roots: raise ValueError('mod "%s" not found (available: %s)' % (key, ', '.join(sorted(roots)) or 'none'))
    _check_id(key); prefix = roots[key]; target = os.path.join(dest_mods_dir, key)
    if os.path.exists(target): shutil.rmtree(target)
    base = os.path.abspath(target)
    for n in src.namelist():
        if not n.startswith(prefix) or n.endswith('/'): continue
        rel = n[len(prefix):]
        out = os.path.abspath(os.path.join(target, rel))
        if not out.startswith(base + os.sep): raise ValueError('unsafe path in zip: ' + n)        # zip-slip guard
        if rel.endswith(('.swf', '.pyc')): continue
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'wb') as f: f.write(src.read(n))
    return key


def _check_id(mid):
    if not ID_RE.match(str(mid)): raise ValueError('bad mod id "%s"' % mid)


# ------------------------------------------------------------------ server plugins of mods
def plugin_dirs(mod_roots):
    """every <mods root>/<id>/server (or <root>/server when the root is itself a mod) that exists"""
    out = []
    for root in mod_roots:
        root = os.path.abspath(root)
        if os.path.isdir(os.path.join(root, 'server')) and os.path.exists(os.path.join(root, 'mod.json')): out.append(os.path.join(root, 'server'))
        for d in sorted(glob.glob(os.path.join(root, '*', 'server'))):
            if os.path.isdir(d): out.append(d)
    return out


def serve_command(server_dir, plugin_folders, data_dir, extra=()):
    cmd = [sys.executable, os.path.join(server_dir, 'funkeyserver.py'), '--data', data_dir]
    for p in plugin_folders: cmd += ['--plugins', p]
    return cmd + list(extra)


def smoke_test_server(server_dir, plugin_folders, timeout=15):
    """start FunkeyServer with the plugins, log in as a guest, stop it.  -> (problems, log text)"""
    data = tempfile.mkdtemp(); problems = []; lines = []
    cmd = serve_command(server_dir, plugin_folders, data, ['--port', '0', '--bind', '127.0.0.1', '--no-discovery', '--no-console'])
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=data)
    import threading
    threading.Thread(target=lambda: [lines.append(l) for l in p.stdout], daemon=True).start()
    port = None; end = time.time() + timeout
    try:
        while time.time() < end and port is None:
            for l in list(lines):
                m = re.search(r'Listening on port (\d+)', l)
                if m: port = int(m.group(1))
            if p.poll() is not None: break
            time.sleep(0.1)
        if port is None: problems.append('the server did not start'); return problems, ''.join(lines)
        s = socket.create_connection(('127.0.0.1', port), timeout=5); s.settimeout(3)
        s.sendall(b'<a_lgu/>\0')
        try: ok = b'a_lgu' in s.recv(4096)
        except socket.timeout: ok = False
        if not ok: problems.append('guest login failed')
        s.close(); time.sleep(0.3)
    finally:
        p.terminate()
        try: p.wait(5)
        except subprocess.TimeoutExpired: p.kill()
        shutil.rmtree(data, ignore_errors=True)
    log = ''.join(lines)
    for l in log.splitlines():
        if re.search(r'plugins?: (cannot load|.* skipped|.* failed to start)|on_(login|message|close) failed', l): problems.append(l.strip())
    return problems, log
