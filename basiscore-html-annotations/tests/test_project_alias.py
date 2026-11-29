import sys, unittest, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from plan_data_source import plan, REGISTRY
from detect_semantics import detect
class ProjectAliases(unittest.TestCase):
    def test_project_purposes(self):
        for purpose in ('list','show','category','breadcrumb','category_breadcrumb'):
            self.assertEqual(plan('project',purpose,lid=1)['parameterCandidates']['mid'],19)
    def test_relationships_both_directions(self):
        matrix=json.loads(REGISTRY.read_text())['relatedParameter']['valueMapping']
        for origin,row in matrix.items():
            for dest,value in row.items():
                if 'service' not in (origin,dest): continue
                a='project' if origin=='service' else origin
                b='project' if dest=='service' else dest
                p=plan(b,'related',origin_content=a,lid=1,usedforid=123)
                self.assertEqual(p['parameterCandidates'],plan(dest,'related',origin_content=origin,lid=1,usedforid=123)['parameterCandidates'])
        self.assertEqual(plan('project','related',origin_content='project')['parameterCandidates']['blgid'],629)
    def test_missing_and_conflict(self):
        self.assertIsNone(plan('project','related',origin_content='event')['parameterCandidates']['blgid'])
        self.assertIn('blgid conflicts with documented relationship',plan('article','related',origin_content='project',blgid=221)['missing'])
    def test_blog(self):
        for kind in ('list','show'):
            self.assertEqual(detect('',f'blog-{kind}.html')['page']['content'],'article')
        self.assertEqual(plan('project','related',origin_content='blog')['parameterCandidates']['blgid'],1611)
    def test_project_semantics(self):
        d=detect('<section class="related-projects"></section>','project-show.html')
        self.assertEqual(d['page']['content'],'project')
        self.assertEqual(d['regions'][0]['sourcePlan']['parameterCandidates']['blgid'],629)
    def test_independent_list_and_category(self):
        for purpose in ('list','category','category_breadcrumb'):
            self.assertEqual(plan('project',purpose,origin_content='article')['parameterCandidates']['mid'],19)
        self.assertEqual(plan('project','related',origin_content='article')['parameterCandidates']['mid'],1)
    def test_generic_list_review(self):
        d=detect('<section class="bl-list"><article>A</article><article>B</article></section>','blog-list.html')
        self.assertEqual(d['regions'][0]['sourcePlan']['parameterCandidates']['mid'],1)
        self.assertFalse(d['generationAllowed'])
    def test_no_media_guess(self):
        self.assertIn('verified sourcemid',plan('project','media')['missing'])
