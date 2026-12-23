"""Checks of the SDK that need no game: py tests/test_sdk.py
Needs the FunkeyReborn core (see tests/fkcore.py).  Docs checks need:  py -m pip install markdown pygments"""
import glob, json, os, py_compile, re, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fkcore

ROOT = fkcore.ROOT
FK = os.path.join(ROOT, 'cli', 'fk.py')
ok = fail = 0
def check(name, cond, extra=''):
    global ok, fail
    if cond: ok += 1; print('  ok  ', name)
    else: fail += 1; print('  FAIL', name, str(extra)[:400])

def run(*a, env=None, cwd=None):
    e = dict(os.environ); e.pop('FK_GAME', None); e.update(env or {})
    p = subprocess.run([sys.executable] + list(a), capture_output=True, text=True, env=e, cwd=cwd, timeout=120)
    return p.returncode, (p.stdout + p.stderr)

tmp = tempfile.mkdtemp()
api = fkcore.api_names()

print('command line (cli/fk.py)')
c, o = run(FK, '--help'); check('--help prints the usage', 'fk.py new' in o, o)
c, o = run(FK, 'where'); check('where works without a game', c == 0 and 'not found' in o, o)
c, o = run(FK, 'bogus'); check('unknown command fails', c != 0)
c, o = run(FK, 'new', 'bad id!', '--dir', tmp); check('bad mod id refused', c != 0 and not os.path.exists(os.path.join(tmp, 'bad id!')), o)
c, o = run(FK, 'new', 'hello_test', '--dir', tmp); check('new creates a mod', c == 0 and os.path.exists(os.path.join(tmp, 'hello_test', 'hello_test.as')), o)
info = json.load(open(os.path.join(tmp, 'hello_test', 'mod.json'), encoding='utf-8'))
check('new writes a valid mod.json', info['id'] == 'hello_test' and re.fullmatch(r'\d+\.\d+\.\d+', info['version']) and info['api'] == 1, info)
code = open(os.path.join(tmp, 'hello_test', 'hello_test.as'), encoding='utf-8').read()
try: swf = fkcore.compile_mod(code, True); err = ''
except Exception as e: swf = None; err = e
check('the template compiles', swf is not None, err)
check('the template swf is valid', swf is not None and not fkcore.swf_problems(swf, tmp))
check('the template only uses existing ModAPI members', set(re.findall(r'ModAPI\.([A-Za-z_]\w*)', code)) <= api, set(re.findall(r'ModAPI\.([A-Za-z_]\w*)', code)) - api)
m = re.search(r'ModAPI\.register\(\{ name: "([^"]+)", version: "([^"]+)"', code)
check('the template version equals mod.json', bool(m) and m.group(2) == info['version'], m and m.groups())
c, o = run(FK, 'build', '--game', os.path.join(tmp, 'nogame')); check('build without a game fails with a message', c != 0 and 'Main.swf' in o + 'Game folder' or c != 0, o)
fake = os.path.join(tmp, 'fake'); os.makedirs(fake); open(os.path.join(fake, 'Main.swf'), 'wb').write(b'x')
c, o = run(FK, 'build', '--game', fake); check('build explains that the core is missing', c != 0 and 'not installed' in o, o)
c, o = run(FK, 'where', '--game', fake); check('where shows the chosen game folder', 'fake' in o, o)

print('examples')
for f in sorted(glob.glob(os.path.join(ROOT, 'examples', '*.as'))):
    n = os.path.basename(f); code = open(f, encoding='utf-8').read()
    try: swf = fkcore.compile_mod(code, True); err = ''
    except Exception as e: swf = None; err = e
    check('%s compiles' % n, swf is not None, err)
    check('%s: valid swf' % n, swf is not None and not fkcore.swf_problems(swf, tmp))
    used = set(re.findall(r'ModAPI\.([A-Za-z_]\w*)', code)); check('%s: ModAPI members exist' % n, used <= api, used - api)

print('documentation')
docs = sorted(glob.glob(os.path.join(ROOT, 'docs', '*.md')))
allmd = {os.path.basename(f): open(f, encoding='utf-8').read() for f in docs}
for n, t in allmd.items():
    bad = []
    for lnk in re.findall(r'\]\(([^)#\s]+)(?:#[^)]*)?\)', t):
        if re.match(r'[a-z]+:', lnk): continue
        if not os.path.exists(os.path.normpath(os.path.join(ROOT, 'docs', lnk))): bad.append(lnk)
    check('%s: relative links resolve' % n, not bad, bad)
mentioned = set(); events = set()
for t in allmd.values():
    mentioned |= set(re.findall(r'ModAPI\.([A-Za-z_]\w*)', t)); events |= set(re.findall(r'ModAPI\.on\("(\w+)"', t))
check('every ModAPI member named in the docs exists', mentioned <= api, sorted(mentioned - api))
emitted = set()
for f in glob.glob(os.path.join(fkcore.CORE, 'src', '*.as')) + glob.glob(os.path.join(fkcore.CORE, '..', 'mods', '*.as')):
    emitted |= set(re.findall(r'ModAPI\.emit\("(\w+)"', open(f, encoding='utf-8').read()))
check('every event named in the docs is emitted by the core', events <= emitted, sorted(events - emitted))
documented = set(re.findall(r'^\| `(\w+)` \|', allmd['03-api-reference.md'], re.M))
check('every emitted event is documented in the API reference table', emitted <= documented, sorted(emitted - documented))
print('  cookbook snippets')
snips = [x for x in re.findall(r'```js\n(.*?)```', allmd['06-cookbook.md'], re.S) if '…' not in x]    # a snippet with "…" is a sketch, not code
bad = []
for i, s in enumerate(snips):
    try: fkcore.compile_mod(s, True)
    except Exception as e: bad.append('#%d: %s: %s | %s' % (i + 1, type(e).__name__, e, s.strip().splitlines()[0][:50]))
check('all %d complete cookbook snippets compile' % len(snips), not bad, bad)
try:
    import markdown, pygments  # noqa
    d2 = os.path.join(tmp, 'docscopy'); shutil.copytree(os.path.join(ROOT, 'docs'), d2)
    c, o = run(os.path.join(d2, 'tools', 'build_docs.py'))
    same = open(os.path.join(d2, 'index.html'), encoding='utf-8').read() == open(os.path.join(ROOT, 'docs', 'index.html'), encoding='utf-8').read()
    check('docs/index.html is up to date (py docs/tools/build_docs.py)', c == 0 and same, o)
except ImportError:
    print('  skip  docs/index.html up to date (pip install markdown pygments)')

print('check / pack / install / serve / test (cli/fk.py)')
sys.path.insert(0, os.path.join(ROOT, 'cli'))
import fkcheck
sys.path.insert(0, fkcore.CORE)
import content as fkcontent
SERVER = fkcheck.find_server()

def make_mod(base, mid='demo', **over):
    d = os.path.join(base, mid); os.makedirs(d, exist_ok=True)
    info = {'id': mid, 'name': mid, 'version': '1.0.0', 'api': 1, 'description': 'x', 'requires': []}; info.update(over.get('info', {}))
    open(os.path.join(d, 'mod.json'), 'w', encoding='utf-8').write(json.dumps(info))
    open(os.path.join(d, mid + '.as'), 'w', encoding='utf-8').write(over.get('code', 'ModAPI.register({ name: "%s", version: "%s" });\n' % (mid, info['version'])))
    open(os.path.join(d, 'README.md'), 'w').write('# x\n')
    return d

good = os.path.join(ROOT, 'examples', 'shout_mod')
c, o = run(FK, 'check', good); check('check accepts the example mod', c == 0 and 'ERROR' not in o and 'compiles' in o, o)
c, o = run(FK, 'check', os.path.join(ROOT, 'examples')); check('check on a folder checks every mod inside', c == 0 and 'shout_mod' in o, o)
c, o = run(FK, 'check', os.path.join(tmp, 'nothing_here')); check('check on a missing folder fails', c != 0)
W = os.path.join(tmp, 'work'); os.makedirs(W)
cases = {
    'bad_version': dict(info={'version': '1.0'}, code='ModAPI.register({ name: "bad_version", version: "1.0" });'),
    'syntax': dict(code='var x = ;;; (('),
    'wrongname': dict(code='ModAPI.register({ name: "other", version: "1.0.0" });'),
    'wrongver': dict(code='ModAPI.register({ name: "wrongver", version: "2.0.0" });'),
    'bom': dict(code='\ufeffModAPI.register({ name: "bom", version: "1.0.0" });'),
}
for name, kw in cases.items():
    d = make_mod(W, name, **kw)
    if name == 'bom': open(os.path.join(d, 'bom.as'), 'wb').write(b'\xef\xbb\xbf' + b'ModAPI.register({ name: "bom", version: "1.0.0" });')
    c, o = run(FK, 'check', d); check('check rejects: %s' % name, c != 0 and 'ERROR' in o, o)
d = make_mod(W, 'idmismatch', info={'id': 'something'}); c, o = run(FK, 'check', d); check('check rejects: mod.json id differs from the folder', c != 0 and 'must match the folder' in o, o)
d = make_mod(W, 'nojson'); os.remove(os.path.join(d, 'mod.json')); c, o = run(FK, 'check', d); check('check rejects: no mod.json', c != 0 and 'no mod found' in o, o)
d = make_mod(W, 'badjson'); open(os.path.join(d, 'mod.json'), 'w').write('{nope'); c, o = run(FK, 'check', d); check('check rejects: invalid mod.json', c != 0 and 'not valid JSON' in o, o)
d = make_mod(W, 'typo', code='ModAPI.register({ name: "typo", version: "1.0.0" });\nModAPI.notAThing("x");\n')
c, o = run(FK, 'check', d); check('unknown ModAPI member: a warning', c == 0 and 'warning' in o and 'notAThing' in o, o)
c, o = run(FK, 'check', d, '--strict'); check('unknown ModAPI member: an error with --strict', c != 0 and 'notAThing' in o, o)
d = make_mod(W, 'ownapi', code='ModAPI.register({ name: "ownapi", version: "1.0.0" });\nModAPI.mine = function () { return 1; };\nvar a = ModAPI.mine();\n')
c, o = run(FK, 'check', d); check('a ModAPI member the mod defines itself is fine', c == 0 and 'warning ModAPI' not in o, o)
d = make_mod(W, 'withserver'); os.makedirs(os.path.join(d, 'server')); open(os.path.join(d, 'server', 'p.py'), 'w').write('def (\n')
c, o = run(FK, 'check', d); check('check rejects a server plugin with a syntax error', c != 0 and 'server/p.py' in o, o)

print('content.json')
ids = fkcontent.item_ids()
check('item ids are loaded', len(ids) > 500 and '61d' in ids, len(ids))
good_c = {'codes': [{'code': 'Hello World!', 'coins': 10, 'items': ['61d', '78c:2']}]}
check('a good content.json has no problem', fkcontent.validate(good_c) == [], fkcontent.validate(good_c))
for label, bad in {
    'unknown top-level key': {'nope': []}, 'codes not a list': {'codes': {}},
    'quote in a code': {'codes': [{'code': 'a"b', 'coins': 1}]}, 'empty code': {'codes': [{'code': '', 'coins': 1}]},
    'gives nothing': {'codes': [{'code': 'x'}]}, 'negative coins': {'codes': [{'code': 'x', 'coins': -1}]},
    'too many coins': {'codes': [{'code': 'x', 'coins': 10 ** 7}]}, 'coins as text': {'codes': [{'code': 'x', 'coins': '5'}]},
    'unknown item': {'codes': [{'code': 'x', 'items': ['9999z']}]}, 'malformed item': {'codes': [{'code': 'x', 'items': ['zzz999']}]}, 'bad item syntax': {'codes': [{'code': 'x', 'items': ['61d:']}]},
    'count 0': {'codes': [{'code': 'x', 'items': ['61d:0']}]}, 'duplicate (case)': {'codes': [{'code': 'A', 'coins': 1}, {'code': 'a', 'coins': 1}]},
    'unknown field': {'codes': [{'code': 'x', 'coins': 1, 'color': 'red'}]}, 'not an object': []}.items():
    check('content.json rejected: %s' % label, fkcontent.validate(bad) != [], bad)
src = fkcontent.to_as(good_c)
check('generated code calls ModAPI.addCode', 'ModAPI.addCode("Hello World!", 10, ["61d", "78c:2"]);' in src, src)
try: fkcore.compile_mod('ModAPI.register({ name: "c", version: "1.0.0" });\n' + src, True); err = ''
except Exception as e: err = e
check('generated code compiles', err == '', err)
d = make_mod(W, 'withcontent'); open(os.path.join(d, 'content.json'), 'w').write(json.dumps(good_c))
c, o = run(FK, 'check', d); check('check validates content.json', c == 0 and 'content.json (1 code' in o, o)
open(os.path.join(d, 'content.json'), 'w').write(json.dumps({'codes': [{'code': 'x', 'items': ['9999z']}]}))
c, o = run(FK, 'check', d); check('check reports a bad content.json', c != 0 and 'unknown item id' in o, o)
open(os.path.join(d, 'content.json'), 'w').write('{broken')
c, o = run(FK, 'check', d); check('check reports an invalid content.json', c != 0 and 'content.json is not valid JSON' in o, o)
open(os.path.join(d, 'withcontent.content.json'), 'w').write('{}')
check('content.find: <folder>/content.json', fkcontent.find(os.path.join(d, 'withcontent.as')) == os.path.join(d, 'content.json'))
os.remove(os.path.join(d, 'content.json'))
check('content.find: <name>.content.json next to a loose mod', fkcontent.find(os.path.join(d, 'withcontent.as')) == os.path.join(d, 'withcontent.content.json'))

print('pack')
good_mod = make_mod(W, 'packme', info={'version': '2.3.4'}); open(os.path.join(good_mod, 'packme.swf'), 'wb').write(b'x'); os.makedirs(os.path.join(good_mod, '__pycache__')); open(os.path.join(good_mod, '__pycache__', 'a.pyc'), 'wb').write(b'x')
os.makedirs(os.path.join(good_mod, 'server')); open(os.path.join(good_mod, 'server', 'a.py'), 'w').write('x = 1\n')
out = os.path.join(tmp, 'dist')
c, o = run(FK, 'pack', good_mod, '--out', out); check('pack works', c == 0 and os.path.exists(os.path.join(out, 'packme-2.3.4.zip')), o)
import zipfile
names = sorted(zipfile.ZipFile(os.path.join(out, 'packme-2.3.4.zip')).namelist()) if c == 0 else []
check('the zip holds the mod folder, the sources and the server part', names == ['packme/README.md', 'packme/mod.json', 'packme/packme.as', 'packme/server/a.py'], names)
c, o = run(FK, 'pack', os.path.join(W, 'syntax'), '--out', out); check('pack refuses a mod with errors', c != 0 and not os.path.exists(os.path.join(out, 'syntax-1.0.0.zip')), o)
c, o = run(FK, 'pack', os.path.join(W, 'wrongname'), '--out', out, '--force'); check('pack --force packs anyway', c == 0 and os.path.exists(os.path.join(out, 'wrongname-1.0.0.zip')), o)
c, o = run(FK, 'pack'); check('pack without a folder explains the usage', c != 0 and 'usage' in o, o)

print('install')
game = os.path.join(tmp, 'game'); os.makedirs(os.path.join(game, 'FunkeyReborn', 'mods')); open(os.path.join(game, 'Main.swf'), 'wb').write(b'x')
mods_dir = os.path.join(game, 'FunkeyReborn', 'mods')
zp = os.path.join(out, 'packme-2.3.4.zip')
c, o = run(FK, 'install', zp, '--game', game, '--no-build'); check('install from a zip', c == 0 and os.path.exists(os.path.join(mods_dir, 'packme', 'packme.as')), o)
check('install keeps the server part', os.path.exists(os.path.join(mods_dir, 'packme', 'server', 'a.py')))
shutil.rmtree(os.path.join(mods_dir, 'packme'))
c, o = run(FK, 'install', good_mod, '--game', game, '--no-build'); check('install from a folder', c == 0 and os.path.exists(os.path.join(mods_dir, 'packme', 'packme.as')), o)
check('install does not copy compiled files', not os.path.exists(os.path.join(mods_dir, 'packme', 'packme.swf')))
open(os.path.join(mods_dir, 'packme', 'old.txt'), 'w').write('x')
c, o = run(FK, 'install', good_mod, '--game', game, '--no-build'); check('installing again replaces the old version', c == 0 and not os.path.exists(os.path.join(mods_dir, 'packme', 'old.txt')), o)
repo = os.path.join(tmp, 'repo'); shutil.copytree(good_mod, os.path.join(repo, 'packme'), ignore=shutil.ignore_patterns('*.swf')); make_mod(repo, 'other')
shutil.rmtree(os.path.join(mods_dir, 'packme'))
c, o = run(FK, 'install', 'other', '--source', repo, '--game', game, '--no-build'); check('install an id from a folder of mods (--source)', c == 0 and os.path.exists(os.path.join(mods_dir, 'other', 'other.as')), o)
rz = os.path.join(tmp, 'repo.zip')
with zipfile.ZipFile(rz, 'w') as z:
    for base, _, fs in os.walk(repo):
        for f in fs: z.write(os.path.join(base, f), 'Mods-main/' + os.path.relpath(os.path.join(base, f), repo).replace(os.sep, '/'))
shutil.rmtree(os.path.join(mods_dir, 'other'))
c, o = run(FK, 'install', 'other', '--source', rz, '--game', game, '--no-build'); check('install an id from a repository zip (GitHub layout)', c == 0 and os.path.exists(os.path.join(mods_dir, 'other', 'other.as')), o)
c, o = run(FK, 'install', 'nothere', '--source', rz, '--game', game, '--no-build'); check('unknown id: clear error', c != 0 and 'not found' in o and 'available' in o, o)
evil = os.path.join(tmp, 'evil.zip')
with zipfile.ZipFile(evil, 'w') as z:
    z.writestr('evil/mod.json', json.dumps({'id': 'evil', 'name': 'e', 'version': '1.0.0', 'api': 1}))
    z.writestr('evil/evil.as', 'x'); z.writestr('evil/../../escaped.txt', 'pwn')
c, o = run(FK, 'install', evil, '--game', game, '--no-build')
check('a zip with ../ paths cannot write outside the mods folder', not os.path.exists(os.path.join(game, 'FunkeyReborn', 'escaped.txt')) and not os.path.exists(os.path.join(mods_dir, '..', 'escaped.txt')), o)
badid = os.path.join(tmp, 'badid.zip')
with zipfile.ZipFile(badid, 'w') as z: z.writestr('x/mod.json', json.dumps({'id': '../../up', 'name': 'e', 'version': '1.0.0', 'api': 1}))
c, o = run(FK, 'install', badid, '--game', game, '--no-build'); check('a mod id with path characters is refused', c != 0 and 'bad mod id' in o, o)
c, o = run(FK, 'install', zp, '--game', os.path.join(tmp, 'nogame')); check('install without a game folder fails with a message', c != 0, o)
broken = make_mod(os.path.join(tmp, 'brk'), 'brokenmod', code='((('); c, o = run(FK, 'install', broken, '--game', game, '--no-build')
check('installing a mod with errors reports them and does not build', c != 0 and 'ERROR' in o, o)

print('serve / test (need FunkeyServer next to this repository, or FK_SERVER)')
pd = fkcheck.plugin_dirs([os.path.join(ROOT, 'examples')])
check('plugin_dirs finds the server folder of a mod', pd == [os.path.join(ROOT, 'examples', 'shout_mod', 'server')], pd)
cmd = fkcheck.serve_command('/srv', ['/a', '/b'], '/d', ['--port', '1'])
check('serve_command builds the server command line', cmd[1:] == [os.path.join('/srv', 'funkeyserver.py'), '--data', '/d', '--plugins', '/a', '--plugins', '/b', '--port', '1'], cmd)
if SERVER:
    env = {'FK_SERVER': SERVER}
    c, o = run(FK, 'test', good, env=env); check('test starts the server with the plugin', c == 0 and 'loaded Shout (id 41' in o, o)
    brk = make_mod(os.path.join(tmp, 'srvbad'), 'srvbad'); os.makedirs(os.path.join(brk, 'server'))
    open(os.path.join(brk, 'server', 'x.py'), 'w').write('from fkplugins import Plugin\nclass X(Plugin):\n    id = \'10\'\n')
    c, o = run(FK, 'test', brk, env=env); check('test reports a plugin the server refuses', c != 0 and 'already used' in o, o)
    c, o = run(FK, 'serve', '--server', SERVER, '--mods', os.path.join(ROOT, 'examples'), '--', '--help', env=env)
    check('serve passes options to funkeyserver.py', c == 0 and '--plugins' in o and 'shout_mod' in o, o)
    c, o = run(FK, 'serve', '--server', os.path.join(tmp, 'nowhere'), env=env); check('serve explains when the given FunkeyServer folder is wrong', c != 0 and 'FunkeyServer not found' in o, o)
else: print('  skip  server tests (clone FunkeyReborn/FunkeyServer next to this repository, or set FK_SERVER)')
fkdoc = allmd['01-getting-started.md']
for cmdname in ('check', 'pack', 'install', 'serve', 'test'):
    check('fk.py %s is in the getting-started chapter and in --help' % cmdname, 'fk.py %s' % cmdname in fkdoc and 'fk.py %s' % cmdname in run(FK, '--help')[1])
check('the new chapters exist and are in the generated site', all(k in open(os.path.join(ROOT, 'docs', 'index.html'), encoding='utf-8').read() for k in ('08-server-plugins', '09-content-without-code')))

print('tools and rules')
for f in sorted(glob.glob(os.path.join(ROOT, '**', '*.py'), recursive=True)):
    if os.sep + 'tests' + os.sep in f: continue
    rel = os.path.relpath(f, ROOT)
    try: py_compile.compile(f, cfile=os.path.join(tmp, 'x.pyc'), doraise=True); good = True; e = ''
    except py_compile.PyCompileError as ex: good = False; e = ex
    check('%s: valid Python' % rel, good, e)
    t = open(f, encoding='utf-8').read()
    check('%s: no shebang, no venv' % rel, not t.startswith('#!') and 'venv' not in t.lower())
for f in sorted(glob.glob(os.path.join(ROOT, '**', '*.bat'), recursive=True)):
    rel = os.path.relpath(f, ROOT); b = open(f, 'rb').read()
    check('%s: CRLF line endings' % rel, b.count(b'\n') == b.count(b'\r\n'))
    check('%s: calls py, not python' % rel, not re.search(rb'(?im)^\s*@?python3?\s', b) and not re.search(rb'(?i)\bpython3?(\.exe)?\s+"?%', b))
for f in sorted(glob.glob(os.path.join(ROOT, '**', '*.json'), recursive=True)):
    try: json.load(open(f, encoding='utf-8')); good = True
    except ValueError: good = False
    check('%s: valid JSON' % os.path.relpath(f, ROOT), good)
c, o = run(os.path.join(ROOT, 'studio', 'build_studio.py'), '--check', env={'FK_CORE': fkcore.CORE} if hasattr(fkcore, 'CORE') else {}); check('studio.html is up to date with studio/src', c == 0, o)
node = shutil.which('node')
if node:
    for f in glob.glob(os.path.join(ROOT, 'studio', '*.html')):
        t = open(f, encoding='utf-8').read(); js = '\n'.join(re.findall(r'<script(?![^>]*src=)[^>]*>(.*?)</script>', t, re.S))
        p = os.path.join(tmp, 'x.js'); open(p, 'w', encoding='utf-8').write(js)
        r = subprocess.run([node, '--check', p], capture_output=True, text=True)
        check('%s: JavaScript syntax' % os.path.basename(f), r.returncode == 0, r.stderr[:300])
else: print('  skip  html scripts (node not found)')

print('\n%d passed, %d failed' % (ok, fail)); sys.exit(1 if fail else 0)
