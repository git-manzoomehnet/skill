import unittest,sys,json
from pathlib import Path
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'scripts'))
from validate_annotations import validate
from convert_pages import convert
class ServerRepeaterTests(unittest.TestCase):
 def fixture(self):
  h='''<!doctype html><html><body><!-- BC:START id="rep" target="server" command="repeater" source="items" --><section data-bc-region="rep"><!-- BC:START id="rep.item" target="server" command="print" parent="rep" source="items" --><p data-bc-region="rep.item" data-bc-role="face" data-bc-field="title">Example</p><!-- BC:END id="rep.item" --></section><!-- BC:END id="rep" --></body></html>'''
  m={'version':'0.3.0-dev.9','regions':{'rep':{'command':'repeater','target':'server','source':'items','scopeName':'rep'},'rep.item':{'command':'print','target':'server','source':'items','parent':'rep','mode':'single'}},'sources':{'items':{'target':'server','status':'unresolved','fields':['title'],'output':'__UNRESOLVED__'}}}
  return h,m
 def test_nested_server(self):
  h,m=self.fixture();r=validate(h,m);self.assertTrue(r['ok'],r['errors'])
 def test_scope_required(self):
  h,m=self.fixture();del m['regions']['rep']['scopeName'];self.assertFalse(validate(h,m)['ok'])
 def test_client_nested_unverified(self):
  h,m=self.fixture();h=h.replace('target="server" command="repeater"','target="client" command="repeater"');m['regions']['rep']['target']='client';self.assertTrue(any('target does not allow nested' in e for e in validate(h,m)['errors']))
 def test_conversion_blocks(self):
  h,m=self.fixture();self.assertTrue(validate(h,m)['ok']);
  with self.assertRaisesRegex(ValueError,'unsupported conversion repeater'):convert([('default.html',h,m)])
