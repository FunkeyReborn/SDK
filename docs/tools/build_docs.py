# Builds docs/index.html (one self-contained page) from docs/*.md.
# Needs:  py -m pip install markdown pygments
import os, re, sys, json, html
import markdown
from pygments import highlight
from pygments.lexers import get_lexer_by_name, TextLexer
from pygments.formatters import HtmlFormatter

DOCS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # SDK/docs (the .md sources)
OUT = os.path.join(DOCS, 'index.html')
PAGES = [('00-how-it-works', 'How it works', 'The whole project, explained'),
         ('01-getting-started', 'Getting started', 'Install, first mod, dev loop'),
         ('02-language', 'The language', 'What the compiler accepts'),
         ('03-api-reference', 'API reference', 'Events, ModAPI, UI'),
         ('04-game-map', 'Map of the game', 'Architecture and classes'),
         ('05-data-formats', 'Data formats', 'RDF, zones, profile'),
         ('06-cookbook', 'Cookbook', 'Short recipes')]
if os.path.exists(os.path.join(DOCS, '07-as3-bridge.md')):
    PAGES.append(('07-as3-bridge', 'AS3 bridge', 'Running AS3 mini-games'))
if os.path.exists(os.path.join(DOCS, '08-server-plugins.md')):
    PAGES.append(('08-server-plugins', 'Server plugins', 'Python on the server, ModAPI.net'))
if os.path.exists(os.path.join(DOCS, '09-content-without-code.md')):
    PAGES.append(('09-content-without-code', 'Content without code', 'content.json, promo codes'))

def slug(s, sep='-'):
    s = re.sub(r'<[^>]+>', '', s).lower()
    s = re.sub(r'[^\w\- ]', '', s).strip()
    return re.sub(r' ', '-', s)

fmt = HtmlFormatter(nowrap=True, classprefix='tk-')
def code(m):
    lang, body = m.group(1) or 'text', m.group(2)
    try: lx = get_lexer_by_name({'js': 'javascript', 'bat': 'bat'}.get(lang, lang))
    except Exception: lx = TextLexer()
    body = html.unescape(body)
    h = highlight(body, lx, fmt)
    return ('<div class="code"><span class="lang">%s</span><button class="copy" title="Copy">' + icon('copy') + 'Copy</button><pre><code>%s</code></pre></div>') % (html.escape(lang), h)

ICONDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icons')
def icon(name):
    t = open(os.path.join(ICONDIR, name + '.svg'), encoding='utf-8').read()
    t = re.sub(r'<!--.*?-->|<metadata>.*?</metadata>', '', t, flags=re.S).replace(' xmlns:c2pa="http://c2pa.org/manifest"', '')
    t = re.sub(r'\s+', ' ', t).replace('class="lucide lucide-%s"' % name, 'class="lu"').replace('width="24" height="24"', '')
    return t.strip()
PAGE_ICON = {'00-how-it-works': 'map', '01-getting-started': 'rocket', '02-language': 'code-xml', '03-api-reference': 'braces', '04-game-map': 'map',
             '05-data-formats': 'database', '06-cookbook': 'chef-hat', '07-as3-bridge': 'plug', '08-server-plugins': 'blocks', '09-content-without-code': 'database'}
sections, nav = [], []
for key, title, sub in PAGES:
    src = open(os.path.join(DOCS, key + '.md'), encoding='utf-8').read()
    src = re.sub(r'\]\((\d\d-[\w-]+)\.md(#[^)]*)?\)', lambda m: '](#/%s%s)' % (m.group(1), ('/' + m.group(2)[1:]) if m.group(2) else ''), src)
    src = re.sub(r'\]\(README\.md\)', '](#/home)', src)
    md = markdown.Markdown(extensions=['fenced_code', 'tables', 'toc', 'sane_lists'],
                           extension_configs={'toc': {'slugify': lambda v, s: slug(v), 'permalink': False}})
    body = md.convert(src)
    body = re.sub(r'<pre><code>(.*?)</code></pre>', lambda m: code(re.match(r'()(.*)', m.group(1), re.S)), body, flags=re.S)
    body = re.sub(r'<pre><code class="language-(\w+)">(.*?)</code></pre>', code, body, flags=re.S)
    heads = re.findall(r'<h([23]) id="([^"]+)">(.*?)</h\1>', body)
    toc = [(int(l), i, re.sub(r'<[^>]+>', '', t)) for l, i, t in heads]
    n = re.search(r'<h1[^>]*>(.*?)</h1>', body)
    sections.append(dict(key=key, title=title, sub=sub, body=body, toc=toc))
    nav.append((key, title, sub))

data = json.dumps([{'key': s['key'], 'title': s['title'], 'toc': s['toc']} for s in sections])
pages_html = ''.join('<article class="page" id="p-%s" hidden data-key="%s">%s<footer class="pager"></footer></article>' % (s['key'], s['key'], s['body']) for s in sections)
nav_html = ''.join('<a class="nav-item" href="#/%s" data-key="%s"><span class="n">%s</span><span><b>%s</b><small>%s</small></span></a>' % (k, k, icon(PAGE_ICON.get(k, 'book-open')), t, st) for k, t, st in nav)
pyg = HtmlFormatter(classprefix='tk-').get_style_defs('')  # replaced by theme below

TEMPLATE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'docs_template.html'), encoding='utf-8').read()
ICONS = {n: icon(n) for n in ('copy', 'check', 'sun', 'moon', 'arrow-left', 'arrow-right')}
TEMPLATE = re.sub(r'@@ICON:([\w-]+)@@', lambda m: icon(m.group(1)), TEMPLATE)
out = TEMPLATE.replace('@@ICONS@@', json.dumps(ICONS)).replace('@@NAV@@', nav_html).replace('@@PAGES@@', pages_html).replace('@@DATA@@', data)
open(OUT, 'w', encoding='utf-8').write(out)
print('wrote', OUT, len(out) // 1024, 'KB')
