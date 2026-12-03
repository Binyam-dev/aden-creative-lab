"""Local educational model studio. Millimetres throughout."""
import io, json, os, struct, zipfile, math
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from xml.etree import ElementTree as ET
import numpy as np
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties, findfont
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from shapely import constrained_delaunay_triangles
from shapely.ops import unary_union

ROOT=Path(__file__).parent
NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
PALETTE=['#173F67','#F8CC46','#F5F3E9','#37A68B','#E87554']
def polygons(g):
    if g.is_empty:return []
    if g.geom_type=='Polygon':return [orient(g,sign=1)]
    return [p for q in g.geoms for p in polygons(q)] if hasattr(g,'geoms') else []
def text_geometry(text, font):
    from fontTools.ttLib import TTFont
    with TTFont(font) as f: cmap=f.getBestCmap()
    if any(ord(c) not in cmap for c in text if not c.isspace()):raise ValueError('Font does not cover all characters.')
    path=TextPath((0,0),text,size=1,prop=FontProperties(fname=font))
    g=Polygon()
    for ring in path.to_polygons():
        p=Polygon(ring).buffer(0)
        if not p.is_empty:g=g.symmetric_difference(p)
    return g

def font_for(text):
    ethiopic=any('\u1200'<=c<='\u139f' for c in text)
    if ethiopic:
        from matplotlib import font_manager
        paths=[os.getenv('ADEN_ETHIOPIC_FONT'),*[f.fname for f in font_manager.fontManager.ttflist if f.name=='Noto Sans Ethiopic'],r'C:\Windows\Fonts\nyala.ttf']
        for p in paths:
            if p and Path(p).is_file():return p
        raise ValueError('Install Noto Sans Ethiopic or set ADEN_ETHIOPIC_FONT to its local font path.')
    return findfont('DejaVu Sans')

def build(d):
    from shapely.affinity import scale,translate
    text=str(d.get('text','')).strip(); w=float(d.get('width',120)); h=float(d.get('height',50)); b=float(d.get('base',3)); r=float(d.get('raise',1.5))
    if not text or len(text)>48 or any(ord(c)<32 for c in text):raise ValueError('Enter 1–48 printable characters.')
    if not (40<=w<=220 and 25<=h<=180 and 2<=b<=8 and .8<=r<=5):raise ValueError('Dimensions outside supported range.')
    from library import geometry
    custom=geometry(d,w,h,text_geometry,font_for)
    font=font_for(text) if custom is None else None
    from fontTools.ttLib import TTFont
    if font:
        cmap=TTFont(font).getBestCmap()
        if any(ord(c) not in cmap for c in text if not c.isspace()):raise ValueError('Selected font does not cover all characters; choose a font supporting both scripts.')
    base=box(3,3,w-3,h-3).buffer(3,quad_segs=8)
    g=text_geometry(text,font) if custom is None else custom
    if g.is_empty:raise ValueError('Text has no printable outlines.')
    if custom is None:
        x0,y0,x1,y1=g.bounds; s=min((w-12)/(x1-x0),(h-12)/(y1-y0)); g=scale(g,s,s,origin=(0,0)); g=translate(g,w/2-(x0+x1)*s/2,h/2-(y0+y1)*s/2)
    if not base.covers(g):raise ValueError('Model exceeds base outline.')
    g=g.simplify(.015,preserve_topology=True)
    colors=d.get('colors',PALETTE[:2]); colors=[str(c) for c in colors[:2]]
    import re
    if len(colors)!=2 or any(not re.fullmatch('#[0-9a-fA-F]{6}',c) for c in colors):raise ValueError('Invalid colors.')
    return base,g,b,r,colors

def mesh():return {'v':[],'f':[],'index':{}}
def face(m,pts):
    ids=[]
    for pt in pts:
        k=tuple(round(float(x),7) for x in pt)
        if k not in m['index']:m['index'][k]=len(m['v']);m['v'].append(k)
        ids.append(m['index'][k])
    if len(set(ids))==3:m['f'].append(ids)
def cap(m,g,z,up):
    for p in polygons(g):
        for t in constrained_delaunay_triangles(p).geoms:
            q=list(orient(t,sign=1).exterior.coords)[:3]; pts=[(x,y,z) for x,y in q];face(m,pts if up else pts[::-1])
def walls(m,g,z0,z1):
    for p in polygons(g):
        for ring in [p.exterior,*p.interiors]:
            q=list(ring.coords)
            for (x,y),(u,v) in zip(q,q[1:]):
                a=(x,y,z0);b=(u,v,z0);c=(u,v,z1);d=(x,y,z1);face(m,[a,b,c]);face(m,[a,c,d])
def extrude(g,z0,z1):
    m=mesh();cap(m,g,z0,False);cap(m,g,z1,True);walls(m,g,z0,z1);return m
def union_mesh(base,g,b,r):
    m=mesh();cap(m,base,0,False);walls(m,base,0,b);cap(m,base.difference(g),b,True);walls(m,g,b,b+r);cap(m,g,b+r,True);return m
def stl(m):
    out=io.BytesIO();out.write(b'Aden Creative Lab'.ljust(80,b'\0'));out.write(struct.pack('<I',len(m['f'])))
    for f in m['f']:
        v=np.array([m['v'][i] for i in f]);n=np.cross(v[1]-v[0],v[2]-v[0]);n=n/(np.linalg.norm(n) or 1);out.write(struct.pack('<12fH',*n,*v.flatten(),0))
    return out.getvalue()
def mf(parts,colors):
    ET.register_namespace('',NS); tag=lambda s:f'{{{NS}}}{s}'
    root=ET.Element(tag('model'),{'unit':'millimeter','{http://www.w3.org/XML/1998/namespace}lang':'en-US'});res=ET.SubElement(root,tag('resources')); mats=ET.SubElement(res,tag('basematerials'),{'id':'1'})
    for i,c in enumerate(colors):ET.SubElement(mats,tag('base'),{'name':['Base','Raised text'][i],'displaycolor':c.upper()+'FF'})
    for i,m in enumerate(parts):
        obj=ET.SubElement(res,tag('object'),{'id':str(i+2),'type':'model','name':['Base','Raised text'][i],'pid':'1','pindex':str(i)});me=ET.SubElement(obj,tag('mesh'));vs=ET.SubElement(me,tag('vertices'));ts=ET.SubElement(me,tag('triangles'))
        for x,y,z in m['v']:ET.SubElement(vs,tag('vertex'),{'x':str(x),'y':str(y),'z':str(z)})
        for a,b,c in m['f']:ET.SubElement(ts,tag('triangle'),{'v1':str(a),'v2':str(b),'v3':str(c)})
    obj=ET.SubElement(res,tag('object'),{'id':'4','type':'model','name':'Educational plaque'});cs=ET.SubElement(obj,tag('components'))
    for i in [2,3]:ET.SubElement(cs,tag('component'),{'objectid':str(i)})
    build=ET.SubElement(root,tag('build'));ET.SubElement(build,tag('item'),{'objectid':'4'})
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model',ET.tostring(root,encoding='utf-8',xml_declaration=True))
    return out.getvalue()
def checked_model(d):
    from validation import report
    base,g,b,r,colors=build(d)
    parts=[extrude(base,0,b),extrude(g,b,b+r)]; united=union_mesh(base,g,b,r)
    return parts,united,colors,report(base,g,b,r,parts,united)

def check_spec(d):return checked_model(d)[3]

class Handler(BaseHTTPRequestHandler):
    def reply(self,data,typ,status=200,filename=None):
        self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(data)))
        if filename:self.send_header('Content-Disposition',f'attachment; filename="{filename}"')
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.path=='/':self.reply((ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        else:self.reply(b'Not found','text/plain',404)
    def do_POST(self):
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=16000:raise ValueError('Invalid request size')
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):raise ValueError('Expected a JSON object')
            if self.path=='/ai':
                from ai import generate
                self.reply(json.dumps(generate(d.get('prompt'),check_spec)).encode(),'application/json');return
            if self.path not in ('/stl','/3mf','/preview','/validate'):
                self.reply(b'Not found','text/plain',404);return
            parts,united,colors,report=checked_model(d)
            if self.path=='/stl':self.reply(stl(united),'model/stl',filename='aden-model.stl')
            elif self.path=='/3mf':self.reply(mf(parts,colors),'model/3mf',filename='aden-model.3mf')
            elif self.path=='/validate':self.reply(json.dumps(report).encode(),'application/json')
            elif self.path=='/preview':self.reply(json.dumps({'validation':report,'parts':[{'v':m['v'],'f':m['f'],'color':c} for m,c in zip(parts,colors)]}).encode(),'application/json')
            else:self.reply(b'Not found','text/plain',404)
        except Exception as e:self.reply(json.dumps({'error':str(e)}).encode(),'application/json',400)
if __name__=='__main__':
    print('Aden Creative Lab: http://127.0.0.1:8765');ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
