"""Builds S-Guide.html (one self-contained page: icons inlined) from the guide's Markdown.
Usage: python3 build.py <guide folder>   (reads *.md in order, writes S-Guide.html there)"""
import base64, glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mdhtml import convert

G = sys.argv[1]
ORDER = ['01-whats-different.md', '02-icon-map.md', '03-touch-gestures.md',
         '04-pencil-and-controller.md', '05-keyboard-and-mouse.md',
         '06-show-input.md']
# A link to a heading in another chapter goes straight to that heading (one page, one '#'):
# those come first, before a chapter's own link.
LINKS = {f + '#': '#' for f in ORDER}
LINKS.update({f: '#' + f[:-3] for f in ORDER})
LINKS['README.md'] = '#top'
LINKS['../INSTALL.md'] = 'https://github.com/arshlevon/-S-/blob/main/doc/ipad/INSTALL.md'
import re as _re
MARK = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../release/ios/branding/s_mark.svg')).read()
MARK = _re.sub(r'<\?xml[^>]*>|<!--.*?-->|<title>.*?</title>', '', MARK, flags=_re.S).strip()
MARK = MARK.replace('<svg ', '<svg class="mark" ', 1)

sections, tocs = [], []
for f in ORDER:
    md = open(os.path.join(G, f)).read()
    body, toc = convert(md, LINKS)
    sections.append(f'<section id="{f[:-3]}">{body}</section>')
    tocs += [(sid, t) for n, sid, t in toc if n == 1]

html = '\n'.join(sections)

# Icons: SVG files inlined once as <symbol>s, PNGs as one CSS class each.
sym, css, seen = [], [], set()
def rep(m):
    fn = m.group(1)
    key = re.sub(r'[^a-zA-Z0-9]', '_', fn)
    path = os.path.join(G, 'icons', fn)
    if fn.endswith('.svg'):
        if key not in seen:
            seen.add(key)
            s = open(path).read()
            vb = re.search(r'viewBox="([^"]+)"', s).group(1)
            inner = re.sub(r'^<svg[^>]*>', '', s); inner = re.sub(r'</svg>$', '', inner)
            sym.append(f'<symbol id="{key}" viewBox="{vb}">{inner}</symbol>')
        return f'<svg class="ic" aria-hidden="true"><use href="#{key}"/></svg>'
    if key not in seen:
        seen.add(key)
        b = base64.b64encode(open(path, 'rb').read()).decode()
        css.append(f'.{key}{{background-image:url(data:image/png;base64,{b})}}')
    return f'<i class="ic png {key}"></i>'
html = re.sub(r'<img src="icons/([^"]+)" width="32" height="32" alt="">', rep, html)

nav = ''.join(f'<a href="#{sid}">{t}</a>' for sid, t in tocs)
tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'template.html')).read()
out = (tpl.replace('/*ICONCSS*/', '\n'.join(css))
          .replace('<!--SPRITE-->', '<svg width="0" height="0" style="position:absolute">' + ''.join(sym) + '</svg>')
          .replace('<!--MARK-->', MARK).replace('<!--NAV-->', nav).replace('<!--BODY-->', html))
open(os.path.join(G, 'S-Guide.html'), 'w').write(out)
print('S-Guide.html', len(out) // 1024, 'KB;', len(sym), 'svg symbols,', len(css), 'png icons')
