import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from detect_semantics import detect
class SemanticTests(unittest.TestCase):
    def test_related(self):
        r=detect('<section class="related-products"></section>','article-show.html')['regions'][0]['sourcePlan']['parameterCandidates']; self.assertEqual((r['mid'],r['blgid']),(1,221))
    def test_media(self):
        r=detect('<section class="image-gallery"></section><section class="video-gallery"></section><section class="catalog"></section>','product-show.html')['regions']; self.assertEqual([x['sourcePlan']['parameterCandidates']['format'] for x in r],['4','3','pdf'])
    def test_unknown(self):
        self.assertIsNone(detect('<section class="related-products"></section>','default.html')['regions'][0]['sourcePlan'])
    def test_breadcrumb(self):
        for kind,endpoint in [('list','basiscore/navcatid'),('show','basiscore/navigationcat')]:
            self.assertEqual(detect('<nav class="breadcrumb"></nav>',f'product-{kind}.html')['regions'][0]['sourcePlan']['candidateEndpoint'],endpoint)
    def test_header(self):
        self.assertEqual(detect('<header><div class="product-list"></div></header>','default.html')['regions'][0]['status'],'review_required')
    def test_ambiguous_media(self):
        self.assertIsNone(detect('<section class="gallery"></section>','product-show.html')['regions'][0]['sourcePlan'])
    def test_no_generation(self):
        self.assertFalse(detect('<section class="product-list"></section>','product-list.html')['generationAllowed'])
