"""Four-toolhead Fidel (Ge'ez abugida) learning boards for the Snapmaker U1.

Each Fidel row is one consonant written in seven vowel orders. Where an order is
formed by *adding* a mark to the base letter, the mark is split out and printed
in its own colour. Where the order instead *reshapes* the letter (in this font,
usually the 4th "a" and 6th "ə" orders), nothing can be honestly split, so the
cell shows an order key: one to seven dots.

Bodies (one toolhead each):
  T1 plate   - base plate
  T2 letter  - consonant body
  T3 vowel   - split vowel marks and order-key dots
  T4 label   - Latin transliteration, column headers and title

All dimensions are millimetres. Geometry is deterministic: the same inputs
always produce the same meshes.
"""
from dataclasses import dataclass, field
import os
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
from shapely import affinity

# Basic consonant rows of the Fidel, base codepoint -> (Amharic letter name, Latin consonant)
ROWS = [
    (0x1200, 'h'), (0x1208, 'l'), (0x1210, 'h'), (0x1218, 'm'), (0x1220, 's'), (0x1228, 'r'),
    (0x1230, 's'), (0x1238, 'sh'), (0x1240, 'q'), (0x1260, 'b'), (0x1270, 't'), (0x1278, 'ch'),
    (0x1280, 'h'), (0x1290, 'n'), (0x1298, 'ny'), (0x12A0, ''), (0x12A8, 'k'), (0x12B8, 'kh'),
    (0x12C8, 'w'), (0x12D0, ''), (0x12D8, 'z'), (0x12E0, 'zh'), (0x12E8, 'y'), (0x12F0, 'd'),
    (0x1300, 'j'), (0x1308, 'g'), (0x1320, "t'"), (0x1328, "ch'"), (0x1330, "p'"), (0x1338, "ts'"),
    (0x1340, "ts'"), (0x1348, 'f'), (0x1350, 'p'),
]
VOWELS = ['ä', 'u', 'i', 'a', 'e', 'ə', 'o']
BODIES = ['plate', 'letter', 'vowel', 'label']
DEFAULT_COLORS = ['#F5F3E9', '#173F67', '#E0A526', '#37A68B']

# Split acceptance thresholds (documented in docs/FIDEL_METHOD.md)
ALIGN_TOL = 0.35      # mm: outline noise tolerated between the base and vowel forms
NOZZLE = 0.4          # mm: a mark must survive erosion by half a nozzle width
MIN_PART = 0.5        # mm²: smaller fragments are treated as outline noise
MAX_BASE_CHANGE = 0.01  # share of the base letter that may disappear in the vowel form
MARK_SHARE = (0.03, 0.45)  # a mark must be 3–45 % of the vowel-form area

ETHIOPIC_CANDIDATES = [
    os.getenv('ADEN_ETHIOPIC_FONT'),
    '/usr/share/fonts/truetype/noto/NotoSansEthiopic-Bold.ttf',
    r'C:\Windows\Fonts\NotoSansEthiopic-Bold.ttf',
]
LATIN_CANDIDATES = [
    os.getenv('ADEN_LATIN_FONT'),
    '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    r'C:\Windows\Fonts\arialbd.ttf',
]

def _first(paths, what):
    for p in paths:
        if p and Path(p).is_file():
            return p
    raise ValueError(f'Install {what} or set the matching ADEN_*_FONT variable.')

class _Pen(BasePen):
    def __init__(s, gs):
        super().__init__(gs); s.rings = []; s.cur = []
    def _moveTo(s, p): s.cur = [p]
    def _lineTo(s, p): s.cur.append(p)
    def _curveToOne(s, a, b, c):
        x0, y0 = s.cur[-1]
        for i in range(1, 9):
            t = i / 8; m = 1 - t
            s.cur.append((m**3*x0 + 3*m*m*t*a[0] + 3*m*t*t*b[0] + t**3*c[0],
                          m**3*y0 + 3*m*m*t*a[1] + 3*m*t*t*b[1] + t**3*c[1]))
    def _qCurveToOne(s, a, b):
        x0, y0 = s.cur[-1]
        for i in range(1, 7):
            t = i / 6; m = 1 - t
            s.cur.append((m*m*x0 + 2*m*t*a[0] + t*t*b[0], m*m*y0 + 2*m*t*a[1] + t*t*b[1]))
    def _closePath(s):
        if len(s.cur) > 2: s.rings.append(s.cur)
        s.cur = []
    _endPath = _closePath

class Font:
    def __init__(self, path):
        self.f = TTFont(path); self.gs = self.f.getGlyphSet(); self.cmap = self.f.getBestCmap()
        self.upm = self.f['head'].unitsPerEm; self.hmtx = self.f['hmtx']
    def covers(self, text):
        return all(ord(c) in self.cmap for c in text if not c.isspace())
    def glyph(self, ch):
        """Outline of one character in font units (even-odd fill)."""
        name = self.cmap[ord(ch)]; pen = _Pen(self.gs); self.gs[name].draw(pen)
        g = Polygon()
        for r in pen.rings:
            p = Polygon(r).buffer(0)
            if not p.is_empty: g = g.symmetric_difference(p)
        return g, self.hmtx[name][0]
    def text(self, s):
        g = Polygon(); x = 0
        for ch in s:
            if ch.isspace():
                x += self.upm * 0.3; continue
            if ord(ch) not in self.cmap:
                raise ValueError(f'Font does not cover {ch!r}.')
            o, adv = self.glyph(ch); g = g.union(affinity.translate(o, x, 0)); x += adv
        return g

def _parts(g):
    if g.is_empty: return []
    return list(g.geoms) if hasattr(g, 'geoms') else [g]

@dataclass
class Split:
    char: str
    order: int
    clean: bool
    reason: str
    body: object
    mark: object = None
    metrics: dict = field(default_factory=dict)

def split_vowel(font, base_char, char, order, scale):
    """Split one vowel-order glyph into letter body and added mark, both in mm at `scale`."""
    g1 = affinity.scale(font.glyph(base_char)[0], scale, scale, origin=(0, 0))
    gn = affinity.scale(font.glyph(char)[0], scale, scale, origin=(0, 0))
    if order == 1:
        return Split(char, 1, False, 'base form', gn, None, {'mark_share': 0.0, 'base_changed': 0.0})
    best = None
    for dx in (-1.0, -0.5, 0.0, 0.5, 1.0):  # rigid shift only: no scaling, so nothing is faked
        g = affinity.translate(g1, dx, 0)
        lost = g.difference(gn.buffer(ALIGN_TOL)).area / g1.area
        if best is None or lost < best[0]: best = (lost, g, dx)
    lost, g, dx = best
    raw = gn.difference(g.buffer(ALIGN_TOL))
    pieces = [p for p in _parts(raw) if p.area > MIN_PART]
    share = sum(p.area for p in pieces) / gn.area
    m = {'mark_share': round(share, 3), 'base_changed': round(lost, 3), 'pieces': len(pieces), 'shift_mm': dx}
    if lost > MAX_BASE_CHANGE:
        return Split(char, order, False, 'letter reshaped', gn, None, m)
    if len(pieces) != 1:
        return Split(char, order, False, f'{len(pieces)} mark pieces', gn, None, m)
    mark = pieces[0]
    if mark.buffer(-NOZZLE / 2).is_empty:
        return Split(char, order, False, 'mark thinner than nozzle', gn, None, m)
    if not MARK_SHARE[0] <= share <= MARK_SHARE[1]:
        return Split(char, order, False, 'mark size out of range', gn, None, m)
    body = gn.difference(mark)
    body = unary_union([p for p in _parts(body) if p.area > MIN_PART])
    return Split(char, order, True, 'added mark', body, mark, m)

def coverage(glyph_mm=22.0):
    """Run the split on every basic Fidel row (33 x 6 vowel forms)."""
    font = Font(_first(ETHIOPIC_CANDIDATES, 'Noto Sans Ethiopic'))
    scale = glyph_mm / font.upm * 1.4
    out = []
    for base, cons in ROWS:
        for k in range(7):
            s = split_vowel(font, chr(base), chr(base + k), k + 1, scale)
            out.append({'char': s.char, 'row': chr(base), 'order': k + 1, 'clean': s.clean, 'reason': s.reason, **s.metrics})
    return out

def _fit(g, cx, cy, w, h):
    x0, y0, x1, y1 = g.bounds
    k = min(w / (x1 - x0), h / (y1 - y0))
    return affinity.translate(affinity.scale(g, k, k, origin=(0, 0)), cx - (x0 + x1) * k / 2, cy - (y0 + y1) * k / 2)

def _fit_height(g, cx, cy, h, max_w):
    x0, y0, x1, y1 = g.bounds
    k = min(h / (y1 - y0), max_w / (x1 - x0))
    return affinity.translate(affinity.scale(g, k, k, origin=(0, 0)), cx - (x0 + x1) * k / 2, cy - (y0 + y1) * k / 2)

def _label(font, text, cx, baseline, size_mm, max_w):
    """Latin text at a fixed font size (not fitted to its box), so all labels match."""
    g = font.text(text); k = size_mm / font.upm
    x0, _, x1, _ = g.bounds
    if (x1 - x0) * k > max_w: k = max_w / (x1 - x0)
    return affinity.translate(affinity.scale(g, k, k, origin=(0, 0)), cx - (x0 + x1) * k / 2, baseline)

def board(rows, title='ፊደል  FIDEL', cell=(30.0, 44.0), margin=8.0, header=12.0, title_h=16.0):
    """Build planar geometry for a Fidel board. `rows` is a list of base characters, e.g. ['ሀ','ለ']."""
    if not 1 <= len(rows) <= 5: raise ValueError('Choose 1–5 Fidel rows.')
    lookup = {chr(b): c for b, c in ROWS}
    if any(r not in lookup for r in rows): raise ValueError('Rows must be basic Fidel consonants, e.g. ሀ ለ መ.')
    eth = Font(_first(ETHIOPIC_CANDIDATES, 'Noto Sans Ethiopic'))
    lat = Font(_first(LATIN_CANDIDATES, 'Noto Sans'))
    cw, ch = cell
    W = margin * 2 + cw * 7
    H = margin * 2 + title_h + header + ch * len(rows)
    plate = box(0, 0, W, H).buffer(0)  # rounded later
    plate = box(4, 4, W - 4, H - 4).buffer(4, quad_segs=8)
    letters, vowels, labels, report = [], [], [], []
    glyph_h = 24.0
    # Scale: same scale for every glyph so marks align with their base letter
    ref = eth.glyph(rows[0])[0]; rx0, ry0, rx1, ry1 = ref.bounds
    scale = glyph_h / (ry1 - ry0)
    # title and column headers
    t = rows and title
    tg = eth.text('ፊደል').union(affinity.translate(lat.text('FIDEL'), eth.upm * 2.6, 0)) if t else None
    if tg is not None:
        labels.append(_fit_height(tg, W / 2, H - margin - title_h / 2, title_h * 0.62, W - 2 * margin))
    for k, v in enumerate(VOWELS):
        cx = margin + cw * k + cw / 2
        hy = H - margin - title_h - header / 2
        labels.append(_label(lat, f'{k+1} {v}', cx, hy - 2.0, 7.0, cw - 6))
    labels.append(box(margin, H - margin - title_h - header - 0.6, W - margin, H - margin - title_h - header + 0.6))
    for ri, base in enumerate(rows):
        cons = lookup[base]
        y_top = H - margin - title_h - header - ch * ri
        for k in range(7):
            char = chr(ord(base) + k)
            cx = margin + cw * k + cw / 2
            s = split_vowel(eth, base, char, k + 1, scale)
            # place glyph: centre of the *body+mark* union in the glyph zone
            whole = s.body if s.mark is None else s.body.union(s.mark)
            x0, y0, x1, y1 = whole.bounds
            dx = cx - (x0 + x1) / 2; gy = y_top - 4 - glyph_h / 2; dy = gy - (y0 + y1) / 2
            if x1 - x0 > cw - 3:  # wide glyph: shrink body and mark together
                k2 = (cw - 3) / (x1 - x0)
                s.body = affinity.scale(s.body, k2, k2, origin=((x0+x1)/2, (y0+y1)/2))
                if s.mark is not None: s.mark = affinity.scale(s.mark, k2, k2, origin=((x0+x1)/2, (y0+y1)/2))
            letters.append(affinity.translate(s.body, dx, dy))
            if s.mark is not None:
                vowels.append(affinity.translate(s.mark, dx, dy))
            else:
                n = k + 1; r = 1.15; gap = 3.1
                for i in range(n):
                    vowels.append(Point(cx - (n - 1) * gap / 2 + i * gap, y_top - 4 - glyph_h - 3.2).buffer(r, quad_segs=10))
            labels.append(_label(lat, (cons + VOWELS[k]) or VOWELS[k], cx, y_top - ch + 3.5, 6.5, cw - 6))
            report.append({'char': char, 'order': k + 1, 'clean': s.clean, 'reason': s.reason, **s.metrics})
    def clean_union(gs):
        g = unary_union(gs).simplify(0.015, preserve_topology=True)
        return g
    letter = clean_union(letters); vowel = clean_union(vowels).difference(letter); label = clean_union(labels)
    for name, g in (('letter', letter), ('vowel', vowel), ('label', label)):
        if not plate.covers(g): raise ValueError(f'{name} geometry exceeds the plate.')
    if letter.intersection(label).area > 1e-6 or vowel.intersection(label).area > 1e-6:
        raise ValueError('Bodies overlap.')
    return {'plate': plate, 'letter': letter, 'vowel': vowel, 'label': label, 'size_mm': (round(W, 1), round(H, 1)), 'cells': report}

# ---------------------------------------------------------------- meshes and files
PLATE_MM = 2.4
RELIEF_MM = {'letter': 1.6, 'vowel': 1.6, 'label': 1.0}
PLA_G_PER_MM3 = 0.00124

def meshes(b):
    from studio import extrude
    out = {'plate': extrude(b['plate'], 0, PLATE_MM)}
    for name in ('letter', 'vowel', 'label'):
        out[name] = extrude(b[name], PLATE_MM, PLATE_MM + RELIEF_MM[name])
    return out

def check(b, ms):
    from validation import validate_mesh
    rep = {}
    for name in BODIES:
        r = validate_mesh(ms[name])
        z = PLATE_MM if name == 'plate' else RELIEF_MM[name]
        expected = b[name].area * z
        if abs(r['volume_mm3'] - expected) > max(0.05, expected * 1e-4):
            raise ValueError(f'{name} mesh volume does not match its outline.')
        g = b[name]; under = g.difference(g.buffer(-NOZZLE / 2).buffer(NOZZLE / 2)).area / g.area
        rep[name] = {**r, 'solid_pla_g': round(r['volume_mm3'] * PLA_G_PER_MM3, 1), 'area_under_nozzle_pct': round(under * 100, 2)}
    return rep

def u1_3mf(ms, colors=DEFAULT_COLORS, name='Fidel board'):
    """3MF with one object and four parts. Metadata/model_settings.config assigns
    part N to extruder N, the per-part key that Snapmaker Orca's 3MF loader reads
    (src/libslic3r/Format/bbs_3mf.cpp). Other slicers still see four named parts."""
    import io, zipfile
    from xml.etree import ElementTree as ET
    NS = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
    ET.register_namespace('', NS); tag = lambda s: f'{{{NS}}}{s}'
    root = ET.Element(tag('model'), {'unit': 'millimeter', '{http://www.w3.org/XML/1998/namespace}lang': 'en-US'})
    res = ET.SubElement(root, tag('resources')); mats = ET.SubElement(res, tag('basematerials'), {'id': '1'})
    for n, c in zip(BODIES, colors): ET.SubElement(mats, tag('base'), {'name': n, 'displaycolor': c.upper() + 'FF'})
    for i, n in enumerate(BODIES):
        obj = ET.SubElement(res, tag('object'), {'id': str(i + 2), 'type': 'model', 'name': n, 'pid': '1', 'pindex': str(i)})
        me = ET.SubElement(obj, tag('mesh')); vs = ET.SubElement(me, tag('vertices')); ts = ET.SubElement(me, tag('triangles'))
        for x, y, z in ms[n]['v']: ET.SubElement(vs, tag('vertex'), {'x': f'{x:.5f}', 'y': f'{y:.5f}', 'z': f'{z:.5f}'})
        for a, b_, c in ms[n]['f']: ET.SubElement(ts, tag('triangle'), {'v1': str(a), 'v2': str(b_), 'v3': str(c)})
    asm = ET.SubElement(res, tag('object'), {'id': '6', 'type': 'model', 'name': name}); cs = ET.SubElement(asm, tag('components'))
    for i in range(4): ET.SubElement(cs, tag('component'), {'objectid': str(i + 2)})
    bl = ET.SubElement(root, tag('build')); ET.SubElement(bl, tag('item'), {'objectid': '6'})
    cfg = ['<?xml version="1.0" encoding="UTF-8"?>', '<config>', '  <object id="6">',
           f'    <metadata key="name" value="{name}"/>', '    <metadata key="extruder" value="1"/>']
    for i, n in enumerate(BODIES):
        cfg += [f'    <part id="{i + 2}" subtype="normal_part">', f'      <metadata key="name" value="{n}"/>',
                f'      <metadata key="extruder" value="{i + 1}"/>', '    </part>']
    cfg += ['  </object>', '</config>']
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="text/xml"/></Types>')
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model', ET.tostring(root, encoding='utf-8', xml_declaration=True))
        z.writestr('Metadata/model_settings.config', '\n'.join(cfg) + '\n')
    return out.getvalue()

def export(rows, outdir, stem):
    from studio import stl
    import json
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    b = board(rows); ms = meshes(b); rep = check(b, ms)
    (outdir / f'{stem}.3mf').write_bytes(u1_3mf(ms, name=stem))
    for n in BODIES: (outdir / f'{stem}-T{BODIES.index(n) + 1}-{n}.stl').write_bytes(stl(ms[n]))
    summary = {'rows': rows, 'size_mm': b['size_mm'], 'bodies': rep,
               'clean_marks': sum(c['clean'] for c in b['cells'] if c['order'] > 1),
               'vowel_forms': sum(1 for c in b['cells'] if c['order'] > 1), 'cells': b['cells']}
    (outdir / f'{stem}.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    return summary
