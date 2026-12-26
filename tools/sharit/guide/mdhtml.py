"""Small Markdown to HTML converter for the -=S=- guide (headings, paragraphs, lists,
tables, block quotes, code, bold/italic/code/links, raw HTML lines passed through).
Inline tags such as <mark> (what is new in the current release) and <kbd> pass through, and the
Markdown inside them is still converted. A paragraph may start with <mark> or <kbd>; a line that
starts with any other tag is taken as raw HTML."""
import html, re


def slug(t):
    t = re.sub(r'<[^>]+>', '', t)
    t = re.sub(r'[^\w\s-]', '', t.lower()).strip()
    return re.sub(r'[\s]+', '-', t)


def inline(s):
    s = s.replace('\\`', '\x00')
    codes = []
    def keep(m):
        codes.append('<code>' + html.escape(m.group(1)) + '</code>')
        return f'\x01{len(codes)-1}\x02'
    s = re.sub(r'`([^`]+)`', keep, s)
    segs = re.split(r'(<[a-zA-Z/][^>]*>)', s)
    q = []
    for g in segs:
        if re.match(r'<[a-zA-Z/][^>]*>', g):
            q.append(g)
        else:
            q.append(html.escape(g, quote=False))
    g = ''.join(q)
    g = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', r'<img alt="\1" src="\2">', g)
    g = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', g)
    g = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', g)
    g = re.sub(r'(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])', r'<em>\1</em>', g)
    g = re.sub(r'\x01(\d+)\x02', lambda m: codes[int(m.group(1))], g)
    return g.replace('\x00', '`')


def convert(md, link_map=None):
    lines = md.split('\n')
    out, i, toc = [], 0, []
    while i < len(lines):
        L = lines[i]
        if not L.strip():
            i += 1
            continue
        m = re.match(r'(#{1,4}) (.*)', L)
        if m:
            n = len(m.group(1)); t = m.group(2)
            sid = slug(t)
            if n <= 2:
                toc.append((n, sid, re.sub(r'<[^>]+>', '', t)))
            out.append(f'<h{n} id="{sid}">{inline(t)}</h{n}>')
            i += 1
            continue
        if L.startswith('```'):
            j = i + 1
            buf = []
            while j < len(lines) and not lines[j].startswith('```'):
                buf.append(lines[j]); j += 1
            out.append('<pre><code>' + html.escape('\n'.join(buf)) + '</code></pre>')
            i = j + 1
            continue
        if L.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                rows.append(lines[i]); i += 1
            cells = lambda r: [c.strip() for c in re.split(r'(?<!\\)\|', r.strip().strip('|'))]
            head = cells(rows[0]); body = [cells(r) for r in rows[2:]]
            cls = ' class="stack"' if len(head) >= 3 else ''
            t = [f'<div class="tw"><table{cls}><thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in head) + '</tr></thead><tbody>']
            for r in body:
                t.append('<tr>' + ''.join(f'<td>{inline(c.replace(chr(92)+"|", "|"))}</td>' for c in r) + '</tr>')
            t.append('</tbody></table></div>')
            out.append(''.join(t))
            continue
        if re.match(r'\s*([-*]|\d+\.) ', L):
            ordered = bool(re.match(r'\s*\d+\. ', L))
            first = re.match(r'\s*(\d+)\. ', L)
            start = f' start="{first.group(1)}"' if first and first.group(1) != '1' else ''
            items = []
            while i < len(lines) and (re.match(r'\s*([-*]|\d+\.) ', lines[i]) or (lines[i].startswith('  ') and lines[i].strip())):
                if re.match(r'\s*([-*]|\d+\.) ', lines[i]):
                    items.append(re.sub(r'\s*([-*]|\d+\.) ', '', lines[i], count=1))
                else:
                    items[-1] += ' ' + lines[i].strip()
                i += 1
            tag = 'ol' if ordered else 'ul'
            out.append(f'<{tag}{start if ordered else ""}>' + ''.join(f'<li>{inline(x)}</li>' for x in items) + f'</{tag}>')
            continue
        if L.startswith('>'):
            buf = []
            while i < len(lines) and lines[i].startswith('>'):
                buf.append(lines[i][1:].strip()); i += 1
            out.append('<aside class="note">' + inline(' '.join(buf)) + '</aside>')
            continue
        if L.startswith('<') and not re.match(r'<(mark|kbd)>', L):
            buf = []
            while i < len(lines) and lines[i].strip():
                buf.append(lines[i]); i += 1
            out.append('\n'.join(buf))
            continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(r'(#{1,4} |\||```|>|\s*([-*]|\d+\.) )', lines[i]):
            buf.append(lines[i].strip()); i += 1
        out.append('<p>' + inline(' '.join(buf)) + '</p>')
    h = '\n'.join(out)
    if link_map:
        for a, b in link_map.items():
            h = h.replace(f'href="{a}', f'href="{b}')
    return h, toc
