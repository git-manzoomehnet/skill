import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from convert_server import build
class Hierarchy(unittest.TestCase):
 def fixture(self,cmd):
  roles='<li data-bc-role="face-end"><a data-bc-field="title">Leaf</a></li><li data-bc-role="face"><span data-bc-field="title">Branch</span><ul data-bc-child-slot="true"><li>Mock</li></ul></li>' if cmd=='tree' else '<div data-bc-role="face-level-1"><b data-bc-field="question">Q</b><span data-bc-child-slot="true">Mock</span></div><span data-bc-role="face-level-2" data-bc-field="answer">A</span>'
  h=f'<!doctype html><html><body><!-- BC:START id="x" target="server" command="{cmd}" source="s" --><div data-bc-region="x">{roles}</div><!-- BC:END id="x" --></body></html>'
  m={'version':'0.3.0-dev.15','regions':{'x':{'command':cmd,'target':'server','source':'s','idcol':'catid','parentidcol':'parentid','nullvalue':'41990','groupcol':'prpid'}},'sources':{'s':{'target':'server','status':'integrated','output':'db.info','fields':['catid','parentid','title','prpid','question','answer']}}}
  return h,m
 def run_fixture(self,h,m): return build([('x.html',h,m)])[0]['x.html']
 def test_tree(self):
  h,m=self.fixture('tree');s=self.run_fixture(h,m);self.assertIn('level="end"',s);self.assertIn('<ul>@child</ul>',s);self.assertNotIn('Mock',s);self.assertIn('nullvalue="41990"',s)
 def test_view(self):
  h,m=self.fixture('view');s=self.run_fixture(h,m);self.assertIn('level="1"',s);self.assertIn('level="2"',s);self.assertIn('@question',s);self.assertIn('@answer',s)
 def test_fallback(self):
  h,m=self.fixture('view');h=h.replace('</div><!-- BC:END','<p data-bc-role="else-layout">Empty</p></div><!-- BC:END');self.assertIn('<else-layout><p>Empty</p></else-layout>',self.run_fixture(h,m))
 def test_key(self):
  h,m=self.fixture('tree');m['regions']['x']['idcol']='unknown';self.assertRaisesRegex(ValueError,'undeclared idcol',self.run_fixture,h,m)
 def test_filter(self):
  h,m=self.fixture('view');h=h.replace('data-bc-role="face-level-1"','data-bc-role="face-level-1" data-bc-filter="prpid=345"');self.assertIn('filter="prpid=345"',self.run_fixture(h,m))
 def test_missing_slot(self):
  h,m=self.fixture('view');h=h.replace('data-bc-child-slot="true"','');self.assertRaisesRegex(ValueError,'child slot',self.run_fixture,h,m)
