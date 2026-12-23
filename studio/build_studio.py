"""Builds studio.html (one file, nothing to install) from studio/src:   py studio\\build_studio.py [--check]

--check only says whether studio.html is up to date.  Needs the FunkeyReborn core (it compiles src/actions.json).
"""
import glob, json, os, sys
import fkenv  # puts FunkeyReborn/core on sys.path
import modc
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, 'src')
read = lambda *p: open(os.path.join(*p), encoding='utf-8').read()

def build():
    acts = {k: modc.compile_source(v).hex() for k, v in json.loads(read(SRC, 'actions.json')).items()}
    js = '\n'.join(read(f) for f in sorted(glob.glob(os.path.join(SRC, '*.js'))))
    js = js.replace('/*TABLES*/', 'const RDF_T=%s;\nconst ACT=%s;' % (json.dumps(json.loads(read(HERE, 'rdf_tables.json')), separators=(',', ':')), json.dumps(acts, separators=(',', ':'))))
    return read(SRC, 'index.html').replace('/*CSS*/', read(SRC, 'studio.css')).replace('/*JS*/', js)

if __name__ == '__main__':
    out = os.path.join(HERE, 'studio.html'); html = build()
    if '--check' in sys.argv:
        ok = os.path.exists(out) and read(out) == html; print('studio.html is up to date' if ok else 'studio.html is old: run build_studio.py'); sys.exit(not ok)
    open(out, 'w', encoding='utf-8', newline='\n').write(html); print('studio.html: %d KB' % (len(html.encode()) // 1024))
