import unittest,sys,json
from pathlib import Path
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'scripts'))
from convert_pages import convert
from validate_annotations import validate
from convert_repeats import build
class MultiFace(unittest.TestCase):
 def setUp(self):
  self.h=(P/'assets/multiface.preview.html').read_text();self.m=json.loads((P/'assets/bc.manifest.multiface.v0.3.0-dev.7.json').read_text())
 def test_conversion(self):
  o,_=convert([('default.html',self.h,self.m)]);s=o['footer.inc'];self.assertEqual(s.count('<face filter='),3);self.assertIn('instagramF',s);self.assertIn('href="@largetext@"',s);self.assertNotIn('data-bc-',s);self.assertEqual(s.count('@child'),1)
 def test_mismatch(self):
  self.m['regions']['social']['faces'][0]['filter']='odd';self.assertFalse(validate(self.h,self.m)['ok'])
 def test_missing_filter(self):
  self.h=self.h.replace(' data-bc-filter="text=\'اینستاگرام\'"','');self.m['regions']['social']['faces'][0]['filter']=None;self.assertFalse(validate(self.h,self.m)['ok'])
 def test_row_filters(self):
  for old,new in zip(["text='اینستاگرام'","text='واتس اپ'","text='تلگرام'"],['rownumber=1','rownumber>1','odd']):
   self.h=self.h.replace(old,new)
  for f,v in zip(self.m['regions']['social']['faces'],['rownumber=1','rownumber>1','odd']):f['filter']=v
  o,_=convert([('default.html',self.h,self.m)]);self.assertIn('filter="rownumber&gt;1"',o['footer.inc']);self.assertIn('filter="odd"',o['footer.inc'])
