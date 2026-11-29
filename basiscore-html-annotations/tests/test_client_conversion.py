import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from convert_client import build
class Client(unittest.TestCase):
 def fixture(self):
  h='<main><!-- BC:START id="x" target="client" command="print" source="s" --><div data-bc-region="x"><p data-bc-role="face" data-bc-field="title">Example</p><p data-bc-role="mock">Mock</p></div><!-- BC:END id="x" --></main>'
  m={'version':'0.3.0-dev.15','regions':{'x':{'command':'print','target':'client','source':'s','mode':'repeat','previewCount':2}},'sources':{'s':{'target':'client','status':'integrated','output':'db.items','fields':['title']}}};return h,m
 def test_print(self):
  h,m=self.fixture();o,r=build(h,m);self.assertIn('<script type="text/template"><p>@title@</p></script>',o);self.assertNotIn('Mock',o);self.assertFalse(r['deployable']);self.assertIn('<main><div>',o)
 def test_unresolved(self):
  h,m=self.fixture();m['sources']['s']['status']='unresolved';self.assertRaisesRegex(ValueError,'integrated',build,h,m)
 def test_event(self):
  h,m=self.fixture();self.assertRaisesRegex(ValueError,'Event',build,h.replace('<p data-bc-role="face"','<p onclick="go()" data-bc-role="face"'),m)
 def test_list_blocked(self):
  h,m=self.fixture();m['regions']['x']['command']='list';self.assertRaisesRegex(ValueError,'only client Print',build,h.replace('command="print"','command="list"'),m)
 def test_attribute(self):
  h,m=self.fixture();m['sources']['s']['fields'].append('link');o,_=build(h.replace('data-bc-field="title"','data-bc-field="title" data-bc-attr-href="link"'),m);self.assertIn('href="@link@"',o)
