import sys,unittest,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from smart_annotate import annotate
H='<!doctype html><section class="related-products"><article class="card">A</article><article class="card">B</article></section>'
class SmartTests(unittest.TestCase):
 def test_default(self): self.assertEqual(annotate(H,'article-show.html')[0],H)
 def test_approved(self):
  h,m,r=annotate(H,'article-show.html',approved=[0],target='server',lid=1); self.assertTrue(r['validation']['ok']); self.assertEqual(len(m['regions']),1); self.assertEqual(m['sources']['auto.source0']['contract']['parameterCandidates']['mid'],1); self.assertEqual(m['sources']['auto.source0']['contract']['parameterCandidates']['blgid'],221); self.assertEqual(re.sub(r'<!-- BC:.*? -->| data-bc-[\w-]+="[^"]*"','',h),H)
 def test_target(self): self.assertEqual(annotate(H,'article-show.html',approved=[0])[0],H)
 def test_tree(self):
  h='<nav class="breadcrumb"><a>A</a><a>B</a></nav>'; self.assertEqual(annotate(h,'product-list.html',approved=[0],target='server')[0],h)
 def test_existing(self):
  with self.assertRaises(ValueError): annotate(H.replace('class="card"','data-bc-role="face"'),'article-show.html')
 def test_heterogeneous(self): self.assertEqual(annotate(H.replace('>B</article>','>B</article>').replace('<article class="card">B','<article class="other">B'),'article-show.html',approved=[0],target='server')[1]['regions'],{})
