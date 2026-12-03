"""Parametric educational relief templates; all dimensions in mm."""
from shapely.geometry import box, Point, Polygon
from shapely.affinity import scale, translate
from shapely.ops import unary_union

TEMPLATES = {
 'plaque': ('Text plaque', 'ሰላም'),
 'alphabet': ('Alphabet tiles board', 'ሀ ለ ሐ መ ሠ ረ'),
 'bilingual': ('Bilingual vocabulary board', 'ቤት|HOUSE'),
 'math': ('Counting and addition board', '3+2'),
 'shapes': ('Geometry identification board', 'SHAPES'),
 'architecture': ('Ethiopian-inspired architectural elevation', 'ADDIS'),
}

def geometry(d,w,h,text_geometry,font_for):
    kind=d.get('template','plaque'); text=str(d.get('text','')).strip()
    if kind not in TEMPLATES: raise ValueError('Unknown template.')
    if kind=='plaque': return None
    if w<90 or h<55: raise ValueError('Library templates require at least 90 × 55 mm.')
    def label(s,x,y,a,b):
        if not s: raise ValueError('Empty label.')
        g=text_geometry(s,font_for(s));
        if g.is_empty: raise ValueError('Label has no outlines.')
        x0,y0,x1,y1=g.bounds; k=min(a/(x1-x0),b/(y1-y0)); return translate(scale(g,k,k,origin=(0,0)),x-(x0+x1)*k/2,y-(y0+y1)*k/2)
    def frame(x,y,a,b):
        return box(x,y,x+a,y+b).difference(box(x+1.2,y+1.2,x+a-1.2,y+b-1.2))
    gs=[]
    if kind=='alphabet':
        items=text.split(); n=len(items)
        if not 2<=n<=12 or any(len(s)>4 for s in items): raise ValueError('Enter 2–12 space-separated letters or syllables (max 4 characters each).')
        cols=min(4,n); rows=(n+cols-1)//cols; a=(w-12)/cols; b=(h-12)/rows
        for i,s in enumerate(items):
            x=6+(i%cols)*a; y=h-6-(i//cols+1)*b
            gs.extend([frame(x+1,y+1,a-2,b-2),label(s,x+a/2,y+b/2,a-8,b-8)])
    elif kind=='bilingual':
        items=text.split('|')
        if len(items)!=2 or not all(s.strip() for s in items): raise ValueError('Enter two labels separated by |, e.g. ቤት|HOUSE.')
        gs=[label(items[0].strip(),w/2,h*.73,w-16,h*.30),box(8,h/2-.6,w-8,h/2+.6),label(items[1].strip(),w/2,h*.27,w-16,h*.30)]
    elif kind=='math':
        import re
        m=re.fullmatch(r'\s*([0-5])\s*\+\s*([0-5])\s*',text)
        if not m: raise ValueError('Enter addition with operands 0–5, e.g. 3+2.')
        a,b=map(int,m.groups()); gs=[label(f'{a} + {b} = {a+b}',w/2,h*.78,w-16,h*.23)]
        for j,n in enumerate([a,b]):
            for i in range(n): gs.append(Point(w*(.12+.5*j)+i*w*.07,h*.32).buffer(min(w*.025,h*.07),quad_segs=12))
        gs.append(label('+',w/2,h*.32,w*.08,h*.15))
    elif kind=='shapes':
        r=min(w/13,h/5); y=h*.52
        for i,name in enumerate(['CIRCLE','SQUARE','TRIANGLE']):
            x=w*(i+1)/4
            gs.append([Point(x,y).buffer(r,quad_segs=20),box(x-r,y-r,x+r,y+r),Polygon([(x-r,y-r),(x+r,y-r),(x,y+r)])][i]);gs.append(label(name,x,h*.19,w*.22,h*.12))
        gs.append(label(text,w/2,h*.88,w-16,h*.12))
    elif kind=='architecture':
        # Stylized stepped facade, not a measured heritage reconstruction.
        x=w*.18; y=h*.25; a=w*.64; b=h*.56
        facade=box(x,y,x+a,y+b*.70).union(box(x+a*.15,y+b*.70,x+a*.85,y+b*.86)).union(box(x+a*.30,y+b*.86,x+a*.70,y+b))
        openings=[box(w*.46,y,w*.54,y+b*.38)]
        for j in range(3):
            for i in [-1,1]:
                cx=w*.5+i*a*.29; cy=y+b*(.15+j*.20); openings.append(box(cx-a*.055,cy,cx+a*.055,cy+b*.10))
        gs=[facade.difference(unary_union(openings)),label(text,w/2,h*.12,w-16,h*.12)]
    return unary_union(gs).simplify(.015,preserve_topology=True)
