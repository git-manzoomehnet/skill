import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from plan_data_source import plan
class DataSourcePlanner(unittest.TestCase):
 def test_mid(self):
  for content,mid in [('article',1),('product',20),('service',19)]: self.assertEqual(plan(content,'list')['parameterCandidates']['mid'],mid)
 def test_unknown(self): self.assertIsNone(plan('unknown','list')['parameterCandidates']['mid'])
 def test_related(self):
  p=plan('product','related'); self.assertIn('blgid',p['missing']); self.assertFalse(p['generationAllowed'])
 def test_explicit(self):
  p=plan('article','related',lid=2,blgid=17); self.assertEqual(p['parameterCandidates']['blgid'],17); self.assertFalse(p['generationAllowed'])
 def test_show(self): self.assertEqual(plan('product','show')['candidateEndpoint'],'basiscore/view')
 def test_relationship_matrix(self):
  import json
  from plan_data_source import REGISTRY
  r=json.loads(REGISTRY.read_text()); matrix=r['relatedParameter']['valueMapping']; self.assertEqual(sum(map(len,matrix.values())),35)
  for origin, row in matrix.items():
   for dest, value in row.items():
    p=plan(dest,'related',origin_content=origin,lid='fa',usedforid=123); self.assertEqual(p['parameterCandidates']['blgid'],value); self.assertEqual(p['parameterCandidates']['mid'],r['midMappings'][origin]); self.assertFalse(p['generationAllowed'])
 def test_direction(self):
  self.assertEqual(plan('article','related',origin_content='product')['parameterCandidates']['blgid'],218)
  self.assertEqual(plan('product','related',origin_content='article')['parameterCandidates']['blgid'],221)
 def test_missing_relationship(self):
  self.assertIsNone(plan('service','related',origin_content='event')['parameterCandidates']['blgid'])
 def test_conflict(self):
  self.assertIn('blgid conflicts with documented relationship',plan('article','related',origin_content='product',blgid=221)['missing'])
 def test_language_and_fields(self):
  p=plan('news','list',lid='en'); self.assertEqual(p['parameterCandidates']['lid'],2); self.assertEqual(p['parameterCandidates']['mid'],1); self.assertIn('title',p['documentedFields']); self.assertNotIn('description',p['documentedFields'])
 def test_breadcrumb(self):
  p=plan('product','breadcrumb',lid=1); self.assertIn('usedforid',p['missing']); self.assertIn('parentcatid',p['documentedFields'])

 def test_related_mid_origin(self):
  for origin,dest,mid,blgid in [('article','product',1,221),('product','article',20,218),('service','product',19,630),('news','product',1,221)]:
   p=plan(dest,'related',origin_content=origin,lid=1,usedforid=123)
   self.assertEqual(p['parameterCandidates']['mid'],mid)
   self.assertEqual(p['parameterCandidates']['blgid'],blgid)
 def test_missing_origin_no_destination_fallback(self):
  for origin in (None,'unknown'):
   p=plan('product','related',origin_content=origin)
   self.assertIsNone(p['parameterCandidates']['mid']); self.assertIn('mid',p['missing']); self.assertFalse(p['generationAllowed'])
 def test_media_formats(self):
  for kind,value in [('image','4'),('video','3'),('catalog','pdf'),('datasheet','pdf')]:
   p=plan('product','media',lid=1,usedforid=123,media_kind=kind);self.assertEqual(p['parameterCandidates']['format'],value);self.assertEqual(p['parameterCandidates']['sourcemid'],'product');self.assertIsNone(p['parameterCandidates']['mid']);self.assertFalse(p['generationAllowed'])
 def test_media_unknown(self):
  p=plan('service','media',media_kind='zip');self.assertIn('verified sourcemid',p['missing']);self.assertIn('verified media format',p['missing'])
 def test_category_path(self):
  p=plan('product','category_breadcrumb',parentid=1001,lid=1);self.assertEqual(p['candidateEndpoint'],'basiscore/navcatid');self.assertNotIn('usedforid',p['missing']);self.assertIn('id',p['documentedFields'])
 def test_show_requires_object(self): self.assertIn('usedforid',plan('product','show')['missing'])
 def test_owner_no_mid(self): self.assertIsNone(plan('company','company')['parameterCandidates']['mid'])
 def test_independent_list_mid(self): self.assertEqual(plan('product','list',origin_content='article')['parameterCandidates']['mid'],20)
