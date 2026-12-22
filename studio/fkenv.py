r"""Finds the FunkeyReborn core and puts it on sys.path.  Import this first in every tool script.

Lookup order: FK_CORE env var, then <FK_GAME or any folder given on the command line>\FunkeyReborn\core,
then a FunkeyReborn clone next to (or above) this repository.  RUFFLE = where the launcher keeps Ruffle.
"""
import os, sys

def _find():
    here = os.path.dirname(os.path.abspath(__file__)); c = []
    if os.environ.get('FK_CORE'): c.append(os.environ['FK_CORE'])
    games = ([os.environ['FK_GAME']] if os.environ.get('FK_GAME') else []) + [a for a in sys.argv[1:] if os.path.isdir(a)]
    c += [os.path.join(g, 'FunkeyReborn', 'core') for g in games]
    c += [os.path.join(here, up, 'FunkeyReborn', 'core') for up in ('..', '../..', '../../..')]
    for p in c:
        if os.path.isfile(os.path.join(p, 'rdf.py')): return os.path.abspath(p)

CORE = _find()
if CORE is None:
    sys.exit('FunkeyReborn core not found. Install FunkeyReborn into your game folder, or set FK_CORE=<...>\\FunkeyReborn\\core')
sys.path.insert(0, CORE)
RUFFLE = os.path.normpath(os.path.join(CORE, '..', 'launcher', 'ruffle'))
