import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from project_policy import enforce_project_policy,verify_output_includes
from project_workflow import analyze,generate

class ProjectPolicy(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.front=self.root/'front';self.front.mkdir()
    def test_heading_default_and_opt_in(self):
        (self.front/'index.html').write_text('<html><body><h2>News</h2><h3>Editorial</h3><p>Copy</p></body></html>')
        sources={x:{'scope':'index.html','content':'article','purpose':'view','objectKey':x} for x in ('title','editorial','copy')}
        def region(x,sel,role=None):
            return dict(id=x,kind='dynamic',selector=sel,source=x,faces=[{'selector':':self','property':7243,'bindings':[{'selector':':self','field':'answer'}]}],**({'headingRole':role} if role else {}))
        plan={'sources':sources,'pages':{'index.html':{'regions':[region('title','h2'),region('editorial','h3','content'),region('copy','p')]}}}
        analyze(self.front,plan,self.root/'review');generate(self.root/'review',{'editorial':12,'copy':13},self.root/'out')
        code=(self.root/'out/index.bc').read_text();self.assertIn('<h2>News</h2>',code);self.assertNotIn('name="title"',code);self.assertIn('name="editorial"',code)
        p=enforce_project_policy(self.front,{**plan,'dynamicStaticHeadings':True});self.assertIn('title',p['sources'])
    def test_only_distinct_pages_count(self):
        (self.front/'a.html').write_text('<header>Common</header><aside>Unique</aside><aside>Unique</aside>');(self.front/'b.html').write_text('<header>Common</header>')
        def c(r,s,f):return dict(id=r,kind='call',selector=s,fragment=f)
        p={'sources':{},'pages':{'a.html':{'regions':[c('h','header','header.inc'),c('u1','aside:nth-of-type(1)','unique.inc'),c('u2','aside:nth-of-type(2)','unique.inc')]},'b.html':{'regions':[c('h','header','header.inc')]}}}
        out=enforce_project_policy(self.front,p);self.assertEqual(len(out['pages']['a.html']['regions']),1);self.assertEqual(out['policyAudit']['sharedIncludes']['header.inc']['pages'],['a.html','b.html'])
        analyze(self.front,p,self.root/'review');generate(self.root/'review',{},self.root/'out');self.assertFalse((self.root/'out/unique.inc').exists());self.assertIn('<aside>Unique</aside>',(self.root/'out/a.bc').read_text())
    def test_full_inventory_and_different_markup(self):
        (self.front/'a.html').write_text('<aside>A</aside>');(self.front/'b.html').write_text('<aside>B</aside>')
        r={'id':'s','kind':'call','selector':'aside','fragment':'shared.inc'};p={'sources':{},'pages':{'a.html':{'regions':[r]}}}
        with self.assertRaisesRegex(ValueError,'ALL HTML'):enforce_project_policy(self.front,p)
        p['pages']['b.html']={'regions':[r]}
        with self.assertRaisesRegex(ValueError,'equivalence review'):enforce_project_policy(self.front,p)
    def test_final_guard_counts_root_pages(self):
        call='<basis core="call" file="a.inc"></basis>'
        with self.assertRaisesRegex(ValueError,'at least two'):verify_output_includes({'a.bc':call*2,'a.inc':'<div/>'})
        self.assertEqual(verify_output_includes({'a.bc':call,'b.bc':call,'a.inc':'<div/>'})['a.inc'],['a.bc','b.bc'])
