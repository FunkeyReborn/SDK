"""Build + install the mod layer into a U.B. Funkeys folder.

    python build.py <path to the game folder containing Main.swf>

 - backs up Main.swf to Main.swf.orig (once) and always patches from that backup
 - compiles every mods/*.as to <game>/mods/*.swf and writes <game>/mods/mods.txt
"""
import os, sys, shutil, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modc
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)

def main(game, fps=None):
    main_swf = os.path.join(game, 'Main.swf'); orig = main_swf + '.orig'
    if not os.path.exists(orig): shutil.copy(main_swf, orig)
    boots = [modc.compile_source(open(os.path.join(root, 'src', f), encoding='utf-8').read()) for f in ('core.as', 'ui_base.as', 'ui_widgets.as')]
    out, idx = modc.patch_main(open(orig, 'rb').read(), boots, fps)
    # name the top bar drawing of the toolbar (shapes 643/703 in sprite 712) for the widescreen mod
    out = modc.name_shapes(out, 712, {643: '__bar_mc', 703: '__bar2_mc'})
    open(main_swf, 'wb').write(out)
    print('Main.swf patched (bootstrap at tag %d, fps %s)' % (idx, fps or 'unchanged'))
    mods_out = os.path.join(game, 'mods'); os.makedirs(mods_out, exist_ok=True)
    ids = open(os.path.join(root, 'src', 'item_ids.txt')).read().strip()
    fk = open(os.path.join(root, 'src', 'funkey_ids.txt'), encoding='utf-8').read().strip()
    fkg = open(os.path.join(root, 'src', 'funkey_groups.txt'), encoding='utf-8').read().strip()
    zacc = open(os.path.join(root, 'src', 'zone_access.txt'), encoding='utf-8').read().strip()
    marts = open(os.path.join(root, 'src', 'marts.txt'), encoding='utf-8').read().strip()
    i18n = open(os.path.join(root, 'src', 'i18n.txt'), encoding='utf-8').read().strip()
    names = []
    for src in sorted(glob.glob(os.path.join(root, 'mods', '*.as'))):
        name = os.path.splitext(os.path.basename(src))[0]
        code = open(src, encoding='utf-8').read().replace('@IDS@', ids).replace('@FUNKEYS@', fk).replace('@FKG@', fkg).replace('@ZACC@', zacc).replace('@MARTS@', marts).replace('@I18N@', i18n)
        open(os.path.join(mods_out, name + '.swf'), 'wb').write(modc.make_swf(modc.compile_source(code)))
        names.append(name + '.swf'); print('mod compiled:', name)
    lst = os.path.join(mods_out, 'mods.txt')
    have = open(lst).read() if os.path.exists(lst) else '# one mod swf per line (relative to the game folder: mods/xxx.swf)\n'
    for n in names:
        if ('mods/%s' % n) not in have: have += ('' if have.endswith('\n') else '\n') + 'mods/%s\n' % n
    open(lst, 'w').write(have); print('mods.txt:', ', '.join(names))

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--fps')]
    fps = next((int(a.split('=')[1]) for a in sys.argv[1:] if a.startswith('--fps=')), None)
    if len(args) != 1: sys.exit(__doc__ + '\n   optional: --fps=60  (game timeline runs 2x faster: Flash does not interpolate)')
    main(args[0], fps)
