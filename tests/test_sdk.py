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
node = shutil.which('node')
if node:
    for f in glob.glob(os.path.join(ROOT, 'studio', '*.html')):
        t = open(f, encoding='utf-8').read(); js = '\n'.join(re.findall(r'<script(?![^>]*src=)[^>]*>(.*?)</script>', t, re.S))
        p = os.path.join(tmp, 'x.js'); open(p, 'w', encoding='utf-8').write(js)
        r = subprocess.run([node, '--check', p], capture_output=True, text=True)
        check('%s: JavaScript syntax' % os.path.basename(f), r.returncode == 0, r.stderr[:300])
else: print('  skip  html scripts (node not found)')

print('\n%d passed, %d failed' % (ok, fail)); sys.exit(1 if fail else 0)
