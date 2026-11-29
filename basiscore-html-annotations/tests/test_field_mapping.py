import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from smart_annotate import annotate
from map_fields import map_fields
class Mapping(unittest.TestCase):
 def fixture(self):
  h='<section class="related-products"><article class="card"><h3>A</h3><img src="a.jpg" alt="A"><a href="a">More</a></article><article class="card"><h3>B</h3></article></section>'
  return annotate(h,'article-show.html',approved=[0],target='server',lid=1)[:2]
 def test_review(self):
  h,m=self.fixture(); o,_,r=map_fields(h,m); self.assertEqual(o,h); self.assertEqual(len(r['proposals']),4)
 def test_apply(self):
  h,m=self.fixture(); _,_,r=map_fields(h,m); o,_,r=map_fields(h,m,[p['id'] for p in r['proposals']]); self.assertIn('data-bc-field="title"',o); self.assertIn('data-bc-attr-src="image"',o); self.assertIn('<h3>B</h3>',o); self.assertFalse(r['generationAllowed'])
 def test_unknown(self):
  h,m=self.fixture(); self.assertRaises(ValueError,map_fields,h,m,['999:bad'])
 def test_missing_field(self):
  h,m=self.fixture(); m['sources']['auto.source0']['fields'].remove('image'); _,_,r=map_fields(h,m); self.assertNotIn('image',[p['field'] for p in r['proposals']])
