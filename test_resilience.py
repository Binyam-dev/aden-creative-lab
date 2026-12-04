import unittest
import ai,studio
from test_ai import spec,response
def offline(p):raise ai.AIError("offline")
class Resilience(unittest.TestCase):
 def test_math_fallback(self):
  for a in range(6):
   for b in range(6):
    with self.subTest(a=a,b=b):
     r=ai.generate_resilient(f"Create a math board {a}+{b}",studio.check_spec,offline)
     self.assertEqual(r["source"],"fallback");self.assertTrue(r["validation"]["passed"])
 def test_other_fallbacks(self):
  for p in ["Amharic alphabet","English alphabet","ፊደል","shapes","geometry","architecture","facade","ቤት|HOUSE","plaque: ሰላም","nameplate: HELLO","text: ABC","plaque: TEST","alphabet width 180 mm","shapes height 80 mm"]:
   with self.subTest(p=p):self.assertTrue(ai.generate_resilient(p,studio.check_spec,offline)["validation"]["passed"])
 def test_correction(self):
  r=ai.generate_resilient("house",studio.check_spec,lambda p:response(spec(base="10",width=300)))
  self.assertEqual(r["spec"]["base"],8);self.assertEqual(r["spec"]["width"],220);self.assertEqual(r["source"],"ollama");self.assertIn("base",r["adjustments"])
 def test_reject(self):
  for p in ["make a dragon","9+8","3*2","a|b|c"]:
   with self.subTest(p=p),self.assertRaises(ai.AIError):ai.generate_resilient(p,studio.check_spec,offline)
 def test_invalid_json(self):
  r=ai.generate_resilient("3+2",studio.check_spec,lambda p:{"message":{"content":"not JSON"}})
  self.assertEqual(r["source"],"fallback")
