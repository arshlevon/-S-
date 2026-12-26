"""-=S=- guide: writes the icon map (02-icon-map.md's tables) and its icon files.
Usage: python3 gen_icons.py <guide folder> <SF Symbol tiles folder>
Reads icon_rows.json (each icon of the Touch interface, by mode, from the 12-09 icon key) and
the app's own icon files in release/datafiles/; meanings.py holds what each one does."""
import json, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from meanings import M
from rows import all_rows
B = os.path.normpath(os.path.join(HERE, '../../../release/datafiles')) + '/'
OUT = sys.argv[1]
SFT = sys.argv[2]
os.makedirs(OUT + '/icons', exist_ok=True)
rows = all_rows()
TILE = '#2c2c2e'

def dat_svg(name):
    d = open(B + 'icons/' + name, 'rb').read()
    rx, ry = d[4], d[5]; body = d[8:]; n = len(body) // 18
    co = body[:n*6]; col = body[n*6:]
    pad = rx * 0.14; vb = rx + 2*pad
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-pad:.1f} {-pad:.1f} {vb:.1f} {vb:.1f}" width="36" height="36">',
           f'<rect x="{-pad:.1f}" y="{-pad:.1f}" width="{vb:.1f}" height="{vb:.1f}" rx="{vb*0.22:.1f}" fill="{TILE}"/>']
    for t in range(n):
        c = col[t*12:t*12+4]
        if c[3] == 0: continue
        p = ' '.join(f'{co[t*6+i*2]},{ry-co[t*6+i*2+1]}' for i in range(3))
        fc = f'#{c[0]:02x}{c[1]:02x}{c[2]:02x}'
        op = '' if c[3] == 255 else f' opacity="{c[3]/255:.2f}"'
        out.append(f'<polygon points="{p}" fill="{fc}" stroke="{fc}" stroke-width=".4"{op}/>')
    out.append('</svg>')
    return ''.join(out)

def svg_tile(name, folder=B + 'icons_svg/'):
    s = open(folder + name).read()
    s = re.sub(r'<\?xml[^>]*>', '', s); s = re.sub(r'<!--.*?-->', '', s, flags=re.S).strip()
    # Inkscape's own notes: their namespaces go with the <svg> tag, and no browser draws the icon.
    s = re.sub(r'<sodipodi:namedview[^>]*/>|<sodipodi:namedview.*?</sodipodi:namedview>', '', s, flags=re.S)
    s = re.sub(r'\s(?:inkscape|sodipodi):[\w-]+="[^"]*"', '', s)
    m = re.search(r'viewBox="([^"]+)"', s)
    x, y, w, h = [float(v) for v in m.group(1).split()] if m else (0, 0, 1600, 1600)
    inner = re.sub(r'^<svg[^>]*>', '', s, count=1); inner = re.sub(r'</svg>\s*$', '', inner)
    pad = w * 0.2; vb = w + 2*pad
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x-pad} {y-pad} {vb} {vb}" width="36" height="36">'
            f'<rect x="{x-pad}" y="{y-pad}" width="{vb}" height="{vb}" rx="{vb*0.22}" fill="{TILE}"/>'
            f'<g fill="#eeeeee">{inner}</g></svg>')

def icon_file(image):
    if image.startswith('Blender toolbar icon'):
        n = os.path.basename(image.split()[-1]); fn = n[:-4] + '.svg'
        open(OUT + '/icons/' + fn, 'w').write(dat_svg(n))
        return fn, 'Blender toolbar icon'
    if image.startswith('SF'):
        n = image.split()[-1]; fn = 'sf-' + n + '.png'
        shutil.copy(os.path.join(SFT, n + '.png'), OUT + '/icons/' + fn)
        return fn, f'SF Symbol `{n}`'
    if image.startswith('SVG'):
        n = image.split()[1]; fn = 'svg-' + n
        open(OUT + '/icons/' + fn, 'w').write(svg_tile(n))
        return fn, 'Blender icon' if not n.startswith('sharit') else '-=S=- icon'
    if image.startswith('OWN'):
        # Drawn by the app's code, not a file of its own: a copy in own_icons/.
        n = image.split()[1]; fn = 'own-' + n
        open(OUT + '/icons/' + fn, 'w').write(svg_tile(n, os.path.join(HERE, 'own_icons', '')))
        return fn, '-=S=- icon'
    return None, 'words, no icon'

PART = [
 ('The tool column and its own buttons', ["The column's own buttons"]),
 ('Object Mode', ['Object Mode']), ('Edit Mode: Mesh', ['Edit Mode (Mesh)']),
 ('Sculpt Mode', ['Sculpt Mode']), ('Vertex Paint', ['Vertex Paint']), ('Weight Paint', ['Weight Paint']),
 ('Texture Paint', ['Texture Paint']),
 ('Grease Pencil: Draw Mode', ['Grease Pencil: Draw Mode']), ('Grease Pencil: Sculpt Mode', ['Grease Pencil: Sculpt Mode']),
 ('Grease Pencil: Edit Mode', ['Grease Pencil: Edit Mode']), ('Grease Pencil: Weight Paint', ['Grease Pencil: Weight Paint']),
 ('Grease Pencil: Vertex Paint', ['Grease Pencil: Vertex Paint']),
 ('Edit Mode: Curve', ['Edit Mode (Curve)']), ('Edit Mode: Armature', ['Edit Mode (Armature)']), ('Edit Mode: Text', ['Edit Mode (Text)']),
 ('Edit Mode: Curves (hair)', ['Edit Mode (Curves / hair)']), ('Edit Mode: Surface, Metaball, Lattice', ['Edit Mode (Surface, Metaball, Lattice)']),
 ('Edit Mode: Point Cloud', ['Edit Mode (Point Cloud)']),
 ('Pose Mode', ['Pose Mode']), ('Particle Edit', ['Particle Edit']), ('Curves: Sculpt Mode', ['Curves: Sculpt Mode']),
 ('Image Editor', ['Image Editor: View', 'Image Editor: UV', 'Image Editor: Mask', 'Image Editor: Paint']),
 ('Video Sequencer', ['Video Sequencer: Timeline', 'Video Sequencer: Preview', 'Video Sequencer: Timeline and Preview']),
 ("Node editors, and the Sequencer's timeline in the drawer", ["2D editors' tool controls"]),
]
_groups = list(dict.fromkeys(r['group'] for r in rows))
for _title in ['Sculpt pie', 'Modeling pie', 'Grease Pencil Draw pie', 'Grease Pencil Sculpt pie',
               'Grease Pencil Weight Paint pie', 'Grease Pencil Vertex Paint pie',
               'Grease Pencil Edit pie']:
    PART.append((_title, [g for g in _groups if g.startswith(_title + ': ')]))
PART += [
 ('Top row', ['Top row']), ('Mode row', ['Mode row']),
 ('The toolbar on the right', ['The toolbar on the right (Sculpt)', 'The toolbar on the right']),
]
md = []
missing = set()
used = {r['group'] for r in rows}
for title, groups in PART:
    md.append(f'### {title}\n')
    md.append('| Icon | Name | What it does | Notes |')
    md.append('|---|---|---|---|')
    for g in groups:
        assert g in used, g
        for r in rows:
            if r['group'] != g: continue
            tool = r['tool']; notes = []
            if '(hold menu)' in tool: notes.append('In the hold menu (hold the group\'s button)')
            if '(alternate)' in tool: notes.append('Alternate in the same pie slot')
            name = re.sub(r' \((hold menu|alternate)\)', '', tool)
            if ':' in g and ('pie' in g):
                notes.insert(0, g.split(': ', 1)[1])
            if g == 'The toolbar on the right (Sculpt)': notes.insert(0, 'Sculpt Mode only')
            if g.startswith('Image Editor'): notes.insert(0, g.split(': ')[1])
            if g.startswith('Video Sequencer: '): notes.insert(0, g.split(': ')[1] + ' view')
            fn, kind = icon_file(r['image'])
            meaning = M.get(name)
            if meaning is None: missing.add(name); meaning = ''
            ic = f'<img src="icons/{fn}" width="32" height="32" alt="">' if fn else '<em>words</em>'
            notes.append(kind)
            md.append(f'| {ic} | **{name}** | {meaning} | {"; ".join(notes)} |')
    md.append('')
intro = open(os.path.join(HERE, 'icon_map_intro.md')).read()
open(os.path.join(OUT, '02-icon-map.md'), 'w').write(intro + '\n'.join(md))
# Icon files of an earlier build that the map no longer names (a picture that changed) go.
_used = set(re.findall(r'icons/([^"]+)"', '\n'.join(md)))
for _f in os.listdir(OUT + '/icons'):
    if _f not in _used:
        os.remove(os.path.join(OUT, 'icons', _f))
print('missing meanings:', missing)
print(len(os.listdir(OUT + '/icons')), 'icon files')
