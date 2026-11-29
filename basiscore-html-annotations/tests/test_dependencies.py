import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dependencies import audit

def db(name='x',extra='',member='m',attrs=''):
    return f'<basis core="dbsource" name="{name}" {extra}><member name="{member}" {attrs}/></basis>\n'
class Dependencies(unittest.TestCase):
    def test_shared(self):
        r=audit(db()+ '<basis core="print" datamembername="x.m"/><basis core="print" datamembername="x.m"/>');self.assertEqual(len(r['consumers']),2);self.assertFalse(r['issues'])
    def test_duplicate(self): self.assertEqual(audit(db()+db())['issues'][0]['kind'],'duplicate_output')
    def test_conflict(self): self.assertEqual(audit(db()+db(extra='mid="20"'))['issues'][0]['kind'],'conflicting_output')
    def test_forward(self): self.assertEqual(audit('<basis core="print" datamembername="x.m"/>\n'+db())['issues'][0]['kind'],'forward_reference')
    def test_cross(self): self.assertEqual(audit(db()+'<basis core="print" run="AtClient" datamembername="x.m"/>')['issues'][0]['kind'],'cross_target')
    def test_cycle(self): self.assertTrue(audit(db('x',attrs='postsql="select * from [y.m]"')+db('y',attrs='postsql="select * from [x.m]"'))['cycles'])
    def test_self_sql(self): self.assertFalse(audit(db(attrs='postsql="select * from [x.m]"'))['cycles'])
    def test_include(self): self.assertEqual(audit('<basis core="call" file="header.inc"/>')['includes'][0]['file'],'header.inc')
