r"""fk - tiny command line for mod authors.

    py fk.py where                    show which game folder / core is used
    py fk.py new <id> [--dir DIR]     create DIR\<id>\<id>.as + mod.json from a template
    py fk.py build [--mods DIR ...]   compile mods into the game (runs FunkeyReborn\core\build.py)
    py fk.py check [DIR] [--strict]   validate a mod (mod.json, compile, swf, ModAPI names, content.json, server plugins); no game needed
    py fk.py pack DIR [--out DIR]     check, then zip the mod as <id>-<version>.zip
    py fk.py install WHAT [--source S] [--no-build]
                                      WHAT = mod id (from the Mods repository, or --source folder/zip/URL), a mod folder, a .zip, or a pack made with the Studio
    py fk.py serve [--mods DIR ...] [--plugins DIR ...] [--server DIR] [-- server options]
                                      start FunkeyServer with your server plugins
    py fk.py test [DIR ...]           check + start the server with the mod's plugins and log in (no game needed)

Game folder: %FK_GAME%, or the first folder given with --game, or the folder this repository sits in.
"""
import os, sys, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fkcheck

def game_dir(argv):
    if '--game' in argv: return os.path.abspath(argv[argv.index('--game') + 1])
    if os.environ.get('FK_GAME'): return os.path.abspath(os.environ['FK_GAME'])
    up = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    return up if os.path.exists(os.path.join(up, 'Main.swf')) else None

def core_dir(game): return os.path.join(game, 'FunkeyReborn', 'core') if game else None


def opt(rest, name, many=False):
    """value(s) of --name"""
    vals = [rest[i + 1] for i, a in enumerate(rest[:-1]) if a == name]
    return vals if many else (vals[0] if vals else None)

def mod_folders(args):
    """folders given on the command line (or cwd) -> list of mod folders (a folder that holds mods = all of them)"""
    out = []
    for a in (args or [os.getcwd()]):
        a = os.path.abspath(a)
        if os.path.exists(os.path.join(a, 'mod.json')): out.append(a)
        else:
            out += [os.path.join(a, d) for d in sorted(os.listdir(a)) if os.path.exists(os.path.join(a, d, 'mod.json'))] if os.path.isdir(a) else []
    return out

def positional(rest, with_value=('--game', '--out', '--source', '--mods', '--plugins', '--server', '--data')):
    out = []; skip = False
    for a in rest:
        if skip: skip = False; continue
        if a in with_value: skip = True; continue
        if a.startswith('--'): continue
        out.append(a)
    return out

def show(rep):
    for n in rep.notes: print('  ok      ' + n)
    for w in rep.warnings: print('  warning ' + w)
    for e in rep.errors: print('  ERROR   ' + e)

def run_check(folders, core, strict):
    bad = 0
    for f in folders:
        print('mod ' + os.path.basename(f))
        rep = fkcheck.check_mod(f, core, strict); show(rep)
        if rep.errors: bad += 1
    print('\n%d mod(s) checked, %d with errors' % (len(folders), bad)); return bad

def need_core(game):
    core = fkcheck.find_core(game)
    if not core: sys.exit('FunkeyReborn core not found. Clone https://github.com/FunkeyReborn/FunkeyReborn next to this folder, or set FK_CORE=<...>\\core')
    return core

TEMPLATE = """// %(id)s - %(name)s
// Compiled by FunkeyReborn (a small subset of ActionScript 2: see the SDK docs).
var label = ModAPI.text(ModAPI.top, "%(id)s_txt", 8, 570, 400, 20, "%(name)s loaded", 12, 0x00FF88);
ModAPI.register({ name: "%(id)s", version: "0.1.0" });
"""

def main(argv):
    if not argv or argv[0] in ('-h', '--help'): sys.exit(__doc__)
    cmd, rest = argv[0], argv[1:]
    game = game_dir(rest)
    if cmd == 'where':
        print('game :', game or '(not found - set FK_GAME)'); print('core :', core_dir(game)); return
    if cmd == 'new':
        if not rest or rest[0].startswith('--'): sys.exit('usage: fk.py new <id>')
        mid = rest[0]; base = os.path.abspath(rest[rest.index('--dir') + 1] if '--dir' in rest else os.getcwd())
        if not mid.replace('_', '').replace('-', '').isalnum(): sys.exit('mod id: letters, digits, - and _ only')
        d = os.path.join(base, mid); os.makedirs(d, exist_ok=True)
        info = {'id': mid, 'name': mid, 'version': '0.1.0', 'api': 1, 'author': '', 'description': '', 'requires': []}
        open(os.path.join(d, mid + '.as'), 'w', encoding='utf-8').write(TEMPLATE % {'id': mid, 'name': mid})
        open(os.path.join(d, 'mod.json'), 'w', encoding='utf-8').write(json.dumps(info, indent=2) + '\n')
        print('created', d); print('next: py fk.py build --mods "%s"' % base); return
    if cmd == 'build':
        if not game: sys.exit('Game folder not found. Set FK_GAME or pass --game <folder>.')
        b = os.path.join(core_dir(game), 'build.py')
        if not os.path.exists(b): sys.exit('FunkeyReborn is not installed in ' + game)
        args = [a for a in rest]
        if '--game' in args: i = args.index('--game'); del args[i:i + 2]
        sys.exit(subprocess.call([sys.executable, b, game] + args))
    if cmd == 'check':
        folders = mod_folders(positional(rest))
        if not folders: sys.exit('no mod found (a mod folder holds mod.json)')
        sys.exit(1 if run_check(folders, need_core(game), '--strict' in rest) else 0)
    if cmd == 'pack':
        pos = positional(rest)
        if len(pos) != 1: sys.exit('usage: fk.py pack <mod folder> [--out DIR]')
        folder = os.path.abspath(pos[0]); rep = fkcheck.check_mod(folder, need_core(game))
        show(rep)
        if rep.errors and '--force' not in rest: sys.exit('not packed: fix the errors above (or --force)')
        print('packed:', fkcheck.pack_mod(folder, opt(rest, '--out') or os.getcwd())); return
    if cmd == 'install':
        pos = positional(rest)
        if len(pos) != 1: sys.exit('usage: fk.py install <mod id | mod folder | .zip> [--source FOLDER|ZIP|URL] [--no-build]')
        if not game: sys.exit('Game folder not found. Set FK_GAME or pass --game <folder>.')
        if fkcheck.is_pack(pos[0]):                       # Funkeys and items made with studio/studio.html
            sys.exit(subprocess.call([sys.executable, os.path.join(core_dir(game), 'content.py'), game, 'install', os.path.abspath(pos[0])]))
        mods = os.path.join(game, 'FunkeyReborn', 'mods')
        try: mid = fkcheck.install_mod(pos[0], mods, opt(rest, '--source'))
        except Exception as e: sys.exit('install failed: %s' % e)
        print('installed %s in %s' % (mid, os.path.join(mods, mid)))
        rep = fkcheck.check_mod(os.path.join(mods, mid), need_core(game)); show(rep)
        if rep.errors: sys.exit('the mod has errors (see above): not built')
        if '--no-build' in rest: return
        sys.exit(subprocess.call([sys.executable, os.path.join(core_dir(game), 'build.py'), game]))
    if cmd == 'serve':
        extra = []
        if '--' in rest: i = rest.index('--'); extra = rest[i + 1:]; rest = rest[:i]
        srv = fkcheck.find_server(game, opt(rest, '--server'))
        if not srv: sys.exit('FunkeyServer not found. Clone https://github.com/FunkeyReborn/FunkeyServer next to this folder, or use --server DIR / FK_SERVER')
        plugs = list(opt(rest, '--plugins', True)) + fkcheck.plugin_dirs(opt(rest, '--mods', True) or [os.getcwd()])
        data = os.path.abspath(opt(rest, '--data') or os.path.join(os.getcwd(), 'server_data'))
        print('server :', srv); print('plugins:', ', '.join(plugs) or '(none)')
        sys.exit(subprocess.call(fkcheck.serve_command(srv, plugs, data, extra)))
    if cmd == 'test':
        folders = mod_folders(positional(rest))
        if not folders: sys.exit('no mod found (a mod folder holds mod.json)')
        bad = run_check(folders, need_core(game), '--strict' in rest)
        plugs = fkcheck.plugin_dirs(folders)
        if plugs:
            srv = fkcheck.find_server(game, opt(rest, '--server'))
            if not srv: print('\nserver plugins found but FunkeyServer is not: skipped (clone FunkeyReborn/FunkeyServer next to this folder, or --server DIR)')
            else:
                print('\nstarting FunkeyServer with %d plugin folder(s)...' % len(plugs))
                probs, log = fkcheck.smoke_test_server(srv, plugs)
                for l in log.splitlines():
                    if 'plugins: loaded' in l: print('  ok      ' + l.split('plugins: ', 1)[1])
                for p in probs: print('  ERROR   ' + p)
                bad += 1 if probs else 0
        else: print('\n(no server plugins in these mods)')
        sys.exit(1 if bad else 0)
    sys.exit('unknown command: ' + cmd + '\n' + __doc__)

if __name__ == '__main__': main(sys.argv[1:])
