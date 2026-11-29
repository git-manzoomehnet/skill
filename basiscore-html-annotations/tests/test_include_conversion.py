import unittest,json,sys,copy
from pathlib import Path
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'scripts'))
from convert_pages import convert
class IncludeTests(unittest.TestCase):
 def setUp(self):
  self.h=(P/'assets/nested-includes.preview.html').read_text();self.m=json.loads((P/'assets/bc.manifest.nested.v0.3.0-dev.6.json').read_text())
 def test_extract(self):
  o,r=convert([('default.html',self.h,self.m),('list.html',self.h,self.m)])
  self.assertEqual(set(o),{'default.html','list.html','header.inc','footer.inc','demo.inc'})
  self.assertIn('file="header.inc"',o['default.html']);self.assertNotIn('<header',o['default.html']);self.assertIn('@phone@',o['footer.inc']);self.assertIn('@description@',o['footer.inc']);self.assertIn('href="@url@"',o['header.inc']);self.assertIn('file="demo.inc" run="atclient"',o['default.html']);self.assertFalse(r['deployable']);self.assertTrue(all('data-bc-' not in x and 'BC:START' not in x for x in o.values()))
 def test_conflict(self):
  with self.assertRaisesRegex(ValueError,'Conflicting output'):convert([('default.html',self.h,self.m),('list.html',self.h.replace('نام و شعار ثابت شرکت','different'),self.m)])
 def test_path(self):
  self.m['regions']['site.header']['fragment']='../header.inc'
  with self.assertRaisesRegex(ValueError,'Unsafe'):convert([('default.html',self.h,self.m)])
