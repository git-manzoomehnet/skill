import unittest,json,sys,re
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'scripts'))
from validate_annotations import validate
from convert_repeats import build

class AnnotationTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.html=(P/'assets/showcase.preview.html').read_text(encoding='utf8')
  cls.manifest=json.loads((P/'assets/bc.manifest.v0.2.0.json').read_text(encoding='utf8'))
 def test_valid_showcase(self):
  r=validate(self.html,self.manifest)
  self.assertTrue(r['ok'],r['errors'])
  self.assertEqual(r['regionCount'],16)
  self.assertEqual(r['sourceCount'],8)
  self.assertEqual(r['regions']['catalog.grid']['mocks'],11)
 def test_missing_target_is_blocked(self):
  x=self.html.replace('id="catalog.grid" target="server" command=', 'id="catalog.grid" command=',1)
  self.assertFalse(validate(x,self.manifest)['ok'])
 def test_target_mismatch_is_blocked(self):
  x=self.html.replace('id="catalog.grid" target="server" command=', 'id="catalog.grid" target="client" command=',1)
  self.assertFalse(validate(x,self.manifest)['ok'])
 def test_client_source_cannot_power_server_render(self):
  import copy
  m=copy.deepcopy(self.manifest)
  m['sources']['catalog.products']['target']='client'
  x=validate(self.html,m)
  self.assertFalse(x['ok'])
  self.assertTrue(any('server region cannot consume' in e for e in x['errors']))
 def test_undeclared_field_is_blocked(self):
  x=self.html.replace('data-bc-field="price_text"','data-bc-field="unknown_price"',1)
  self.assertFalse(validate(x,self.manifest)['ok'])
 def test_missing_face_is_blocked(self):
  x=self.html.replace('class="product-card" data-bc-role="face"','class="product-card" data-bc-role="mock"',1)
  self.assertFalse(validate(x,self.manifest)['ok'])
 def test_print_removes_all_mock_records(self):
  c=build(self.html,self.manifest,'catalog.grid')
  self.assertEqual(c.count('<face>'),1)
  self.assertEqual(c.count('@child'),1)
  self.assertEqual(c.count('<article'),1)
  self.assertNotIn('data-bc-',c)
  self.assertNotIn('data-card-name',c)
  self.assertNotIn('☕',c)
  self.assertIn('@name@',c)
  self.assertIn('@image_url@',c)
  self.assertIn('@id@',c)
  self.assertNotIn('run="atclient"',c)
 def test_client_print_activates_atclient(self):
  c=build(self.html,self.manifest,'catalog.price')
  self.assertIn('run="atclient"',c)
  self.assertNotIn('data-bc-role="mock"',c)
 def test_list_proto_is_one_face(self):
  c=build(self.html,self.manifest,'content.newslist')
  self.assertIn('core="list"',c)
  self.assertEqual(c.count('rec-row'),1)
  self.assertIn('@link@',c)
 def test_split_target_files(self):
  server=(P/'generated/server-page.template.html').read_text()
  client=(P/'generated/client-widgets.template.html').read_text()
  self.assertNotIn('run="atclient"',server)
  self.assertIn('run="atclient"',client)
  self.assertIn('core="dbsource"',server)
  self.assertIn('bc-triggers="submit"',client)
 def test_no_secret_in_preview(self):
  self.assertNotIn('Authorization: Bearer',self.html)
  self.assertNotIn('api_key=',self.html)

if __name__=='__main__':unittest.main()
