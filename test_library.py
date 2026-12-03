import unittest, io, zipfile, struct
from collections import Counter
from xml.etree import ElementTree as ET
import studio, library

class LibraryTests(unittest.TestCase):
    def test_templates(self):
        for key,(_,value) in library.TEMPLATES.items():
            with self.subTest(template=key):
                base,g,b,r,c=studio.build(dict(template=key,text=value,width=160,height=90))
                parts=[studio.extrude(base,0,b),studio.extrude(g,b,b+r)]
                m=studio.union_mesh(base,g,b,r)
                for part in [m,*parts]:
                    edges=Counter(); directed=Counter()
                    for a,u,v in part['f']:
                        for x,y in [(a,u),(u,v),(v,a)]:
                            edges[tuple(sorted((x,y)))]+=1;directed[x,y]+=1
                    self.assertTrue(all(n==2 for n in edges.values()))
                    self.assertTrue(all(directed[x,y]==directed[y,x] for x,y in directed))
                raw=studio.stl(m);self.assertEqual(len(raw),84+50*struct.unpack_from('<I',raw,80)[0])
                with zipfile.ZipFile(io.BytesIO(studio.mf(parts,c))) as z:
                    self.assertIsNone(z.testzip());root=ET.fromstring(z.read('3D/3dmodel.model'));ns={'m':studio.NS}
                    self.assertEqual(len(root.findall('.//m:base',ns)),2)
                    self.assertEqual(len(root.findall('.//m:component',ns)),2)
    def test_invalid(self):
        for template,value in [('math','8+2'),('alphabet','A'),('bilingual','HOUSE'),('unknown','x')]:
            with self.assertRaises(ValueError):studio.build(dict(template=template,text=value,width=160,height=90))
if __name__=='__main__':unittest.main()
