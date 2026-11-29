import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from sample_evidence import inspect
class EvidenceTests(unittest.TestCase):
    def test_group(self):
        r=inspect('<basis core="dbsource" name="a" mid="1"><member name="x" type="view"/><member name="y" type="list"/></basis><basis core="dbsource" name="b" mid="1"><member name="z" type="list"/></basis>')
        self.assertEqual(len(r['candidateGroups']),1); self.assertEqual(len(r['candidateGroups'][0]['members']),3); self.assertFalse(r['generationAllowed'])
    def test_conflict(self):
        r=inspect('<basis core="dbsource" name="a" mid="1"><member name="x"/></basis><basis core="dbsource" name="a" mid="20"><member name="x"/></basis>'); self.assertEqual(r['conflictingOutputs'],['a.x'])
