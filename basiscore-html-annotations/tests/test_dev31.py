import sys,tempfile,unittest,json,copy,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from project_contract import compile_sources
from project_workflow import analyze,generate
from bs4 import BeautifulSoup

class Dev31(unittest.TestCase):
    def test_responsive_identical_and_size_difference(self):
        d={'scope':'blog-show.html','purpose':'related','content':'article','destination':'product','current':True,'member':'related-product','imageSize':[120,84]}
        m={**d,'mobileOf':'desktop','member':'irrelevant'}
        for size,expected in [([120,84],1),([288,288],2)]:
            specs={'mobile':{**m,'imageSize':size},'desktop':d}
            for planning in (False,True):
                b,p=compile_sources(specs,{},planning=planning)
                self.assertEqual(len({x['output'] for x in b.values()}),expected)
                self.assertEqual(b['mobile']['output'],'db.related-product'+('-vmobile' if expected==2 else ''))
                if not planning:self.assertEqual(p['blog-show.html'].count('<member '),expected)
    def test_difference_in_other_parameters(self):
        d={'scope':'index.html','content':'article','purpose':'list','categoryId':123,'member':'article-list','imageSize':[100,100]}
        for change in ({'limit':'latest','count':3},{'propertyids':[7244]},{'categoryId':456},{'lid':2},{'link':'article.bc'}):
            b,p=compile_sources({'d':d,'m':{**d,**change,'mobileOf':'d'}},{})
            self.assertEqual(b['m']['output'],'db.article-list-vmobile')
            self.assertEqual(p['index.html'].count('<member '),2)
    def test_mixed_footer_placement_and_missing_footer(self):
        footer='<footer><address>Address</address></footer>'
        floating='<div id="contact-float"><a href="#">Telegram</a></div>'
        main='<main>Do not move me</main>'
        proof={k:'reviewed fixture' for k in ('css','js','parent','presence')}
        regions=[{'id':'footer','kind':'call','selector':'footer','fragment':'footer.inc'}, {'id':'contact-float','kind':'call','selector':'#contact-float','fragment':'float.inc','relocateTo':'footer.inc','relocationReview':proof}, {'id':'social','kind':'dynamic','parent':'contact-float','selector':'#contact-float a','source':'contact','faces':[{'selector':':self','social':'تلگرام','bindings':[{'selector':':self','attr':'href','field':'largetext'}]}]}]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);front=root/'front';front.mkdir();plan={'sources':{'contact':{'scope':'float.inc','content':'company','purpose':'view','objectKey':'company'}},'pages':{}}
            for page,body,rs in [('index.html',main+footer+'  \n  '+floating,regions),('about.html',floating+main+footer,regions),('404.html',floating,regions[1:])]:
                (front/page).write_text('<!doctype html><html><body>'+body+'</body></html>');plan['pages'][page]={'regions':copy.deepcopy(rs)}
            analyze(front,plan,root/'review')
            a=(root/'review/index.html').read_text();b=(root/'review/about.html').read_text();m=json.loads((root/'review/index.html.manifest.json').read_text())
            self.assertLess(a.index('id="contact-float"'),a.index('<!-- BC:END id="footer"'))
            self.assertEqual(m['regions']['footer']['callParts'],2)
            self.assertEqual(m['regions']['social']['parent'],'footer')
            self.assertIn('data-bc-call-owner="footer"',b);self.assertIn('data-bc-call-placement="after"',b)
            generate(root/'review',{'company':123},root/'out');out=root/'out';inc=(out/'footer.inc').read_text()
            self.assertEqual(inc.count('id="contact-float"'),1);self.assertIn('@largetext',inc);self.assertNotIn('Do not move me',inc)
            for page in ['index.bc','about.bc']:
                code=(out/page).read_text();self.assertIn('Do not move me',code);self.assertNotIn('id="contact-float"',code);self.assertEqual(code.count('file="footer.inc"'),1)
            self.assertIn('id="contact-float"',(out/'404.bc').read_text());self.assertFalse((out/'float.inc').exists())
    def test_responsive_full_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);front=root/'front';front.mkdir();(front/'index.html').write_text('<!doctype html><html><body><div id="desktop"><p>Title</p></div><div id="mobile"><span>Title</span></div></body></html>')
            base={'scope':'index.html','purpose':'list','content':'product','categoryId':123,'imageSize':[500,500]}
            def region(id,child,source):return {'id':id,'kind':'dynamic','selector':'#'+id,'source':source,'faces':[{'selector':child,'bindings':[{'selector':':self','field':'title'}]}]}
            plan={'sources':{'d':base,'m':{**base,'imageSize':[300,300]}},'pages':{'index.html':{'regions':[region('desktop','p','d'),region('mobile','span','m')],'responsivePairs':[{'desktop':'d','mobile':'m','member':'product-list'}]}}}
            analyze(front,plan,root/'review');m=json.loads((root/'review/index.html.manifest.json').read_text());self.assertEqual(m['sources']['m']['output'],'db.product-list-vmobile')
            generate(root/'review',{},root/'out');code=(root/'out/index.bc').read_text();self.assertIn('datamembername="db.product-list-vmobile"',code);self.assertIn('name="product-list-vmobile"',code)
