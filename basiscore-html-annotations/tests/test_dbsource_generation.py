import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from generate_dbsource import build
class Generation(unittest.TestCase):
 def req(self,id,purpose='category',scope='page',**kw):
  return dict(id=id,scope=scope,plan=dict(content='product',purpose=purpose,lid=1,parentid=1001,**kw))
 def test_merge(self):
  r=build([self.req('a'),self.req('b','category_breadcrumb')]); self.assertEqual(len(r['drafts']),1); self.assertIn('request="navcatid"',r['drafts'][0]['code']); self.assertFalse(r['generationAllowed'])
 def test_dedup(self):
  r=build([self.req('a'),self.req('b')]); self.assertEqual(r['bindings']['a'],r['bindings']['b'])
 def test_scope(self):
  self.assertEqual(len(build([self.req('a'),self.req('b',scope='other')])['drafts']),2)
 def test_unknown_request(self):
  self.assertFalse(build([self.req('a','list')])['drafts'])
 def test_bad_id(self):
  a=self.req('a'); a['plan']['parentid']='bad'; self.assertTrue(build([a])['blocked'])
 def test_unknown_option(self):
  a=self.req('a'); a['options']={'mid':1}; self.assertTrue(build([a])['blocked'])
