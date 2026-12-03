import unittest,json,threading,urllib.request,urllib.error
from unittest.mock import patch
from http.server import ThreadingHTTPServer
import ai,studio,library
from validation import validate_mesh

def spec(**kw):return dict(template='bilingual',text='ቤት|HOUSE',width=160,height=90,base=3,**{'raise':1.5},colors=['#173F67','#F8CC46']) | kw

def response(d):return {'message':{'content':json.dumps(d)}}
class AITests(unittest.TestCase):
 def test_all_templates(self):
  for k,(_,t) in library.TEMPLATES.items():
   with self.subTest(k=k):
    result=ai.generate('educational model',studio.check_spec,lambda p:response(spec(template=k,text=t)))
    self.assertTrue(result['validation']['passed'])
 def test_retry_and_schema(self):
  calls=[]
  def mock(p):
   calls.append(p.copy());return response(spec(width=999) if len(calls)==1 else spec())
  self.assertEqual(ai.generate('house',studio.check_spec,mock)['spec']['width'],160);self.assertEqual(len(calls),2);self.assertEqual(calls[0]['format'],ai.SCHEMA)
 def test_bad_specs(self):
  for d in [spec(width=True),spec(width=float('nan')),spec(colors=['x','y']),spec(template='code'),spec(extra='exec'),spec(template='math',text='9+8'),spec(text='')]:
   with self.subTest(d=d),self.assertRaises(ai.AIError):ai.generate('test',studio.check_spec,lambda p:response(d))
 def test_contrast(self):
  r=ai.generate('house',studio.check_spec,lambda p:response(spec(colors=['#FFFFFF','#FFFFFF'])))
  self.assertTrue(r['colors_adjusted']);self.assertGreater(ai.contrast(r['spec']['colors']),4.5)
 def test_unavailable(self):
  def bad(p):raise ai.AIError('offline')
  with self.assertRaises(ai.AIError):ai.generate('house',studio.check_spec,bad)
 def test_invalid_prompt(self):
  for p in ['',None,'x'*1001]:
   with self.assertRaises(ValueError):ai.generate(p,studio.check_spec)
 def test_open_mesh(self):
  with self.assertRaises(ValueError):validate_mesh({'v':[[0,0,0],[1,0,0],[0,1,0]],'f':[[0,1,2]]})
 def test_http(self):
  server=ThreadingHTTPServer(('127.0.0.1',0),studio.Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
  def post(path,d):
   with urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{server.server_port}/{path}',data=json.dumps(d).encode(),headers={'Content-Type':'application/json'})) as r:return r.read()
  try:
   for path in ['preview','validate','stl','3mf']:self.assertTrue(post(path,spec()))
   with patch('ai.generate',side_effect=lambda p,c:ai_generate(p,c)):
    self.assertEqual(json.loads(post('ai',{'prompt':'house'}))['spec']['template'],'bilingual')
  finally:server.shutdown();server.server_close();thread.join()
ai_generate=lambda p,c: original(p,c,lambda x:response(spec()))
original=ai.generate
if __name__=='__main__':unittest.main()
