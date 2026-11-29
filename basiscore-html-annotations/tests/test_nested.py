import unittest,json,sys,copy
from pathlib import Path
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'scripts'))
from validate_annotations import validate
from convert_repeats import build
class NestedTests(unittest.TestCase):
 def setUp(self):
  self.h=(P/'assets/nested-includes.preview.html').read_text();self.m=json.loads((P/'assets/bc.manifest.nested.v0.3.0-dev.5.json').read_text())
 def test_valid(self):
  r=validate(self.h,self.m);self.assertTrue(r['ok'],r['errors']);self.assertEqual(r['regionCount'],12);self.assertEqual(r['regions']['site.header.menu']['faces'],1)
 def test_wrong_parent(self):
  self.m['regions']['demo.group.inner']['parent']='site.footer';self.assertFalse(validate(self.h,self.m)['ok'])
 def test_crossing(self):
  self.assertFalse(validate(self.h.replace('BC:END id="demo.group.inner"','BC:END id="site.header.menu"'),self.m)['ok'])
 def test_child_field(self):
  self.assertFalse(validate(self.h.replace('data-bc-field="phone"','data-bc-field="unknown"'),self.m)['ok'])
 def test_fragment_required(self):
  del self.m['regions']['site.header']['fragment'];self.assertFalse(validate(self.h,self.m)['ok'])
 def test_conversion_deferred(self):
  with self.assertRaisesRegex(ValueError,'Nested conversion deferred'):build(self.h,self.m,'site.header.menu')
 def test_duplicate(self):
  self.assertFalse(validate(self.h+self.h,self.m)['ok'])
 def test_parent_marker(self):
  self.assertFalse(validate(self.h.replace('parent="demo.group"','parent="site.footer"'),self.m)['ok'])

 def test_leaf_commands_rejected(self):
  from validate_annotations import load_registry
  for cmd,props in load_registry().items():
   if props['allowsChildren']:continue
   with self.subTest(cmd=cmd):
    h=self.h.replace('id="demo.group.inner" target="client" command="group"',f'id="demo.group.inner" target="client" command="{cmd}"')
    m=copy.deepcopy(self.m);m['regions']['demo.group.inner']['command']=cmd
    self.assertTrue(any('parent command '+cmd+' ' in e and 'does not allow' in e for e in validate(h,m)['errors']))
 def test_registry_edit_is_used(self):
  from unittest.mock import patch
  from validate_annotations import load_registry
  registry=load_registry();registry['group']['allowsChildren']=False
  with patch('validate_annotations.load_registry',return_value=registry):
   self.assertTrue(any('parent command group' in e for e in validate(self.h,self.m)['errors']))

 def test_pending_annotated_rejected(self):
  self.m['headerMenuDecisions'][0]['status']='pending';self.assertFalse(validate(self.h,self.m)['ok'])
 def test_missing_submenu_rejected(self):
  self.m['headerMenuDecisions'][0]['hasSubmenu']=False;self.assertFalse(validate(self.h,self.m)['ok'])
 def test_static_header_elements(self):
  from bs4 import BeautifulSoup
  h=BeautifulSoup(self.h,'html.parser').header
  for el in h.select('div a, div img, a[href="/en"], a[href="/products"], a[href="/about"], a[href="/history"]'):
   self.assertFalse(any(k.startswith('data-bc-') for k in el.attrs))

 def test_footer_pending_annotated(self):
  self.m['footerMenuDecisions'][0].update(region='site.footer.phone',status='pending');self.assertFalse(validate(self.h,self.m)['ok'])
 def test_footer_missing_submenu(self):
  self.m['footerMenuDecisions'][0].update(region='site.footer.phone',status='dynamic',hasSubmenu=False);self.assertFalse(validate(self.h,self.m)['ok'])
 def test_footer_separate_contacts(self):
  for key in ('phone','address','email','fax'):
   self.assertEqual(self.m['regions']['site.footer.'+key]['parent'],'site.footer')
  self.assertNotIn('site.footer.contact',self.m['regions'])

 def test_footer_about_independent(self):
  r=self.m['regions']['site.footer.about'];self.assertEqual(r['parent'],'site.footer');self.assertEqual(r['command'],'print');self.assertEqual(self.m['sources'][r['source']]['fields'],['description']);self.assertTrue(validate(self.h,self.m)['ok'])
