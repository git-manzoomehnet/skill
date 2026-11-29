import unittest,sys,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from smart_annotate import annotate
from map_fields import map_fields
from convert_server import build
from audit_dependencies import audit
from validate_annotations import validate
import test_hierarchy,test_client_conversion
from convert_client import build as client
H='<main><section class="related-products"><article class="card"><h3>A</h3><img src="a.jpg" alt="A"><a href="a">More</a></article><article class="card"><h3>B</h3></article></section></main>'
class Integration(unittest.TestCase):
 def mapped(self):
  h,m,r=annotate(H,'article-show.html',approved=[0],target='server',lid=1)
  self.assertTrue(r['validation']['ok']); self.assertEqual(m['sources']['auto.source0']['contract']['parameterCandidates']['blgid'],221)
  _,_,r=map_fields(h,m); h,m,_=map_fields(h,m,[p['id'] for p in r['proposals']]); self.assertTrue(validate(h,m)['ok']); return h,m
 def test_unresolved_pipeline(self):
  h,m=self.mapped(); self.assertRaisesRegex(ValueError,'unresolved source',build,[('article.html',h,m)])
 def test_server_pipeline(self):
  h,m=self.mapped(); m['sources']['auto.source0'].update(status='integrated',output='rel.product') # synthetic test contract only
  h='<basis core="dbsource" source="basiscore" name="rel" mid="1" lid="1" usedforid="[##cms.query.id##]"><member name="product" type="list" blgid="221"/></basis>'+h
  o,r=build([('article.html',h,m)]); s=o['article.html']; self.assertIn('@title',s); self.assertIn('class="card"',s); self.assertNotIn('data-bc-',s); self.assertFalse(r['deployable']); self.assertFalse(audit(s)['issues'])
 def test_hierarchy_dependencies(self):
  for cmd in ('tree','view'):
   h,m=test_hierarchy.Hierarchy().fixture(cmd); s=build([('x.html',h,m)])[0]['x.html']; self.assertEqual(audit(s)['issues'][0]['kind'],'unresolved'); self.assertIn('@child',s)
 def test_client_dependencies(self):
  h,m=test_client_conversion.Client().fixture(); s,r=client(h,m); self.assertFalse(r['deployable']); self.assertEqual(audit(s)['issues'][0]['kind'],'unresolved'); self.assertFalse(audit('<basis core="dbsource" run="AtClient" name="db"><member name="items"/></basis>'+s)['issues'])
