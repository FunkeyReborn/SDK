r"""fk - tiny command line for mod authors.

    py fk.py where                    show which game folder / core is used
    py fk.py new <id> [--dir DIR]     create DIR\<id>\<id>.as + mod.json from a template
    py fk.py build [--mods DIR ...]   compile mods into the game (runs FunkeyReborn\core\build.py)

Game folder: %FK_GAME%, or the first folder given with --game, or the folder this repository sits in.
"""
import os, sys, json, subprocess

def game_dir(argv):
    if '--game' in argv: return os.path.abspath(argv[argv.index('--game') + 1])
    if os.environ.get('FK_GAME'): return os.path.abspath(os.environ['FK_GAME'])
    up = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    return up if os.path.exists(os.path.join(up, 'Main.swf')) else None

def core_dir(game): return os.path.join(game, 'FunkeyReborn', 'core') if game else None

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
    sys.exit('unknown command: ' + cmd + '\n' + __doc__)

if __name__ == '__main__': main(sys.argv[1:])
