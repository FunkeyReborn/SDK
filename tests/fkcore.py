"""Finds the FunkeyReborn core and compiles mods the way core/build.py does, without needing the game.

The core is looked for in: $FK_CORE, <repo>/../FunkeyReborn/core (a clone next to this repository),
<repo>/FunkeyReborn/core (CI checkout) and <game folder>/FunkeyReborn/core (this repository inside the game).
"""
import glob, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def find_core():
    cands = [os.environ.get('FK_CORE', ''), os.path.join(ROOT, '..', 'FunkeyReborn', 'core'), os.path.join(ROOT, 'FunkeyReborn', 'core'),
             os.path.join(ROOT, '..', '..', 'FunkeyReborn', 'core')]
    for c in cands:
        if c and os.path.exists(os.path.join(c, 'modc.py')): return os.path.abspath(c)
    sys.exit('FunkeyReborn core not found. Clone https://github.com/FunkeyReborn/FunkeyReborn next to this repository or set FK_CORE=<...>/core')


CORE = find_core()
sys.path.insert(0, CORE)
import modc, swfcheck  # noqa: E402

_ph = None


def placeholders():
    """the data the real build injects: @IDS@ @FUNKEYS@ @FKG@ @ZACC@ @MARTS@ @I18N@ (files of core/src, which are in the repository)"""
    global _ph
    if _ph is None:
        rd = lambda n: open(os.path.join(CORE, 'src', n), encoding='utf-8').read().strip()
        _ph = {'@IDS@': rd('item_ids.txt'), '@FUNKEYS@': rd('funkey_ids.txt'), '@FKG@': rd('funkey_groups.txt'),
               '@ZACC@': rd('zone_access.txt'), '@MARTS@': rd('marts.txt'), '@I18N@': rd('i18n.txt')}
    return _ph


def fill(code):
    for k, v in placeholders().items(): code = code.replace(k, v)
    return code


def compile_mod(path_or_code, is_code=False):
    """-> swf bytes. Raises on a syntax error of the mod language."""
    code = path_or_code if is_code else open(path_or_code, encoding='utf-8').read()
    return modc.make_swf(modc.compile_source(fill(code)))


def swf_problems(swf_bytes, tmpdir):
    p = os.path.join(tmpdir, 'check.swf'); open(p, 'wb').write(swf_bytes)
    r = swfcheck.check(p)
    return r.get('problems', r) if isinstance(r, dict) else r


def api_names():
    """every ModAPI.<name> the core (and the bundled mods) define"""
    names = set()
    srcs = glob.glob(os.path.join(CORE, 'src', '*.as')) + glob.glob(os.path.join(CORE, '..', 'mods', '*.as'))
    for f in srcs:
        names |= set(re.findall(r'ModAPI\.([A-Za-z_]\w*)\s*=', open(f, encoding='utf-8').read()))
    return names
