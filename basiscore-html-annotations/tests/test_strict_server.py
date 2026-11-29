import unittest,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'scripts'))
from convert_server import build
import test_server_repeater
class StrictServer(unittest.TestCase):
 def fixture(self):
  h,m=test_server_repeater.ServerRepeaterTests().fixture();m['sources']['items'].update(status='integrated',output='db.items');return h,m
 def test_repeater(self):
  h,m=self.fixture();o,r=build([('default.html',h,m)]);s=o['default.html'];self.assertIn('core="repeater" name="rep"',s);self.assertIn('@title</p>',s);self.assertNotIn('@title@',s);self.assertFalse(r['deployable'])
 def test_unresolved(self):
  h,m=self.fixture();m['sources']['items']['status']='unresolved'
  with self.assertRaisesRegex(ValueError,'unresolved source'):build([('default.html',h,m)])
 def test_client(self):
  h,m=self.fixture();m['regions']['rep']['target']='client'
  with self.assertRaisesRegex(ValueError,'client region'):build([('default.html',h,m)])
