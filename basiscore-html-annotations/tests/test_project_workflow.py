import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from project_contract import *
from project_workflow import analyze,generate

class Dev25(unittest.TestCase):
    def test_schema(self):
        self.assertEqual(sum(len(v['fields']) for v in SCHEMAS.values()),63)
        self.assertEqual(field_filter(5,9873),'prpid=9873');self.assertEqual(field_filter(10,8141),'prpid=8141');self.assertEqual(field_filter(1,7246),'typeid=250');self.assertEqual(field_filter(5,7283),'typeid=240')
        self.assertIn('linkedin',social_text(5,2));self.assertNotIn('LinkedIn',social_text(5,2))
    def test_source_dedup(self):
        s={'scope':'show.html','content':'product','current':True}
        b,p=compile_sources({'info':{**s,'purpose':'view'},'info2':{**s,'purpose':'view'},'related':{**s,'purpose':'related','destination':'article','propertyids':[7244],'imageSize':[350,250]},'nav':{**s,'purpose':'navigation'}},{})
        self.assertEqual(b['info']['output'],b['info2']['output']);self.assertEqual(p['show.html'].count('<basis '),1);self.assertEqual(p['show.html'].count('<member '),3);self.assertIn('blgid="218"',p['show.html']);self.assertIn('00350x00250prp',b['related']['fields']);self.assertIn('type_159',b['related']['fields'])
    def test_id_gate(self):
        s={'contact':{'scope':'footer.inc','content':'company','purpose':'view','objectKey':'company'}}
        self.assertEqual(set(requirements(s)['required']),{'company'})
        with self.assertRaisesRegex(ValueError,'Missing project IDs'):compile_sources(s,{})
        with self.assertRaisesRegex(ValueError,'Invalid id'):compile_sources(s,{'company':'[##x##]'})
    def test_limits(self):
        self.assertEqual(card_page_size(3),12);self.assertEqual(card_page_size(5),20)
        s={'scope':'index.html','content':'article','categoryId':12,'purpose':'list'}
        b,p=compile_sources({'latest':{**s,'limit':'latest','count':3},'all':s},{})
        self.assertIn('perpage="3"',p['index.html']);self.assertNotIn('perpage',b['all']['member']);self.assertNotIn('order',p['index.html'])
    def test_service_mid(self):
        s={'scope':'show.html','content':'service','purpose':'related','current':True,'destination':'article','midAmbiguous':True}
        b,p=compile_sources({'r':s},{'service.mid':1});self.assertIn('blgid="222"',p['show.html'])
        b,p=compile_sources({'r':{**s,'mid':19} },{});self.assertIn('blgid="631"',p['show.html'])
    def test_media(self):
        b,p=compile_sources({'a':{'scope':'a.html','content':'article','purpose':'media','objectId':123,'mediaKind':'image'}},{})
        self.assertIn('sourcemid="1"',p['a.html']);self.assertIn('largeimg',b['a']['fields'])
    def test_unlearned_property(self):
        with self.assertRaisesRegex(ValueError,'Unlearned property'):compile_sources({'a':{'scope':'a.html','content':'article','purpose':'list','categoryId':123,'propertyids':[9999]}},{})
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);front=root/'front';front.mkdir();raw='<!doctype html><html><body><header><a href="/">Home</a></header><section id="news"><h2>News</h2><div><article><a href="mock"><h3>One</h3><img src="mock.jpg" alt="One" width="350" height="250"></a></article><article><a href="mock"><h3>Two</h3><img src="mock.jpg"></a></article></div></section><footer><div class="address">Address</div><div class="phone">Phone</div></footer></body></html>'
            (front/'index.html').write_text(raw)
            plan={'sources':{'articles':{'scope':'index.html','content':'article','purpose':'list','categoryKey':'news','imageSize':[350,250],'limit':'latest','count':3},'contact':{'scope':'footer.inc','content':'company','purpose':'view','objectKey':'contact'}},'pages':{'index.html':{'regions':[{'id':'header','kind':'call','selector':'header','fragment':'header.inc'},{'id':'home','kind':'static','selector':'header a'},{'id':'news','kind':'dynamic','selector':'#news','source':'articles','faces':[{'selector':'article:nth-of-type(1)','mocks':['article:nth-of-type(2)'],'bindings':[{'selector':'h3','field':'title'},{'selector':'a','attr':'href','template':'/@link'},{'selector':'img','attr':'src','template':'/@00350X00250prp'},{'selector':'img','attr':'alt','field':'title'}]}]},{'id':'footer','kind':'call','selector':'footer','fragment':'footer.inc'},{'id':'adr','kind':'dynamic','selector':'.address','parent':'footer','source':'contact','faces':[{'selector':':self','property':9872,'bindings':[{'selector':':self','field':'answer'}]}]},{'id':'phone','kind':'dynamic','selector':'.phone','parent':'footer','source':'contact','faces':[{'selector':':self','property':7283,'bindings':[{'selector':':self','field':'answer'}]}]}]}}}
            analyze(front,plan,root/'review');req=json.loads((root/'review/project-requirements.json').read_text());self.assertEqual(set(req['required']),{'news','contact'})
            with self.assertRaisesRegex(ValueError,'Missing project IDs'):generate(root/'review',{},root/'bad')
            generate(root/'review',{'news':12,'contact':13},root/'out');s=(root/'out/index.bc').read_text();f=s;self.assertFalse((root/'out/footer.inc').exists());self.assertFalse((root/'out/header.inc').exists())
            self.assertIn('catid="12"',s);self.assertIn('<h2>News</h2>',s);self.assertIn('src="/@00350X00250prp"',s);self.assertIn('href="/@link"',s);self.assertNotIn('Two',s);self.assertEqual(f.count('core="dbsource"'),2);self.assertEqual(f.count('core="print"'),3);self.assertIn('typeid=240',f);self.assertIn('typeid=244',f);self.assertNotIn('BC:',s)
    def test_fixed_schema_view(self):
        b,p=compile_sources({'a':{'scope':'p.html','content':'product','purpose':'view','current':True}},{})
        self.assertIn('usedforid="[##cms.query.id##]"',p['p.html']);self.assertIn('question',b['a']['fields']);self.assertEqual(SPEC_EXCLUDE,'typeid not in (150,159,160,161,162,144)')
class Dev27(unittest.TestCase):
    def test_combined_menu_and_static_roundtrip(self):
        import re
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); front=root/'front'; front.mkdir()
            markup='<!doctype html><html><body><div id="cursor"></div><header><span class="company">Company</span><a href="/">Home</a></header>\n<nav><span class="name">Name</span></nav><main>Fixed</main><div id="search"><input type="search"></div></body></html>'
            sources={'h':{'scope':'header.inc','content':'company','purpose':'view','objectKey':'company'},'m':{'scope':'menu.inc','content':'company','purpose':'view','objectKey':'company'}}
            regions=[{'id':'cursor','kind':'call','selector':'#cursor','fragment':'cursor.inc'},{'id':'search','kind':'call','selector':'#search','fragment':'search-modal.inc'},{'id':'header','kind':'call','selector':'header','fragment':'header.inc'},{'id':'menu','kind':'call','selector':'nav','fragment':'menu.inc'},{'id':'company','kind':'dynamic','selector':'.company','parent':'header','source':'h','faces':[{'selector':':self','property':9855,'bindings':[{'selector':':self','field':'answer'}]}]},{'id':'name','kind':'dynamic','selector':'.name','parent':'menu','source':'m','faces':[{'selector':':self','property':9855,'bindings':[{'selector':':self','field':'answer'}]}]},{'id':'fixed','kind':'static','selector':'main'}]
            pages={p:{'regions':regions} for p in ('index.html','about.html')}
            for p in pages:(front/p).write_text(markup)
            analyze(front,{'sources':sources,'pages':pages},root/'review')
            for p in pages:
                annotated=(root/'review'/p).read_text(); m=json.loads((root/'review'/(p+'.manifest.json')).read_text())
                self.assertNotIn('BC:STATIC',annotated);self.assertEqual(m['staticRegions'],[])
                self.assertEqual(sum(v['command']=='call' for v in m['regions'].values()),1)
                self.assertEqual(m['regions']['header']['callParts'],2);self.assertEqual(m['regions']['company']['parent'],'header')
                self.assertEqual(re.sub(r'<!-- BC:(?:START|END)[^>]* -->| data-bc-[\w-]+="[^"]*"','',annotated),markup)
            generate(root/'review',{'company':12},root/'out')
            menu=(root/'out/header.inc').read_text()
            self.assertIn('<header>',menu);self.assertIn('<nav>',menu);self.assertEqual(menu.count('core="dbsource"'),1);self.assertEqual(menu.count('core="print"'),2)
            self.assertFalse((root/'out/menu.inc').exists());self.assertFalse((root/'out/cursor.inc').exists());self.assertFalse((root/'out/search-modal.inc').exists())
            self.assertIn('id="cursor"',menu);self.assertIn('id="search"',menu);self.assertNotIn('core="call"',menu)
            self.assertNotIn('id="search"',(root/'out/index.bc').read_text())
            self.assertNotIn('id="cursor"',(root/'out/index.bc').read_text())
            self.assertEqual((root/'out/index.bc').read_text().count('file="header.inc"'),1)
            self.assertIn('<main>Fixed</main>',(root/'out/index.bc').read_text())
    def test_nested_legacy_menu_and_search_flatten(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);front=root/'front';front.mkdir()
            (front/'index.html').write_text('<!doctype html><html><body><header><nav>Menu</nav><div id="search">Search</div></header><main>Fixed</main></body></html>')
            regs=[{'id':'h','kind':'call','selector':'header','fragment':'header.inc'},{'id':'m','kind':'call','selector':'nav','fragment':'menu.inc','parent':'h'},{'id':'s','kind':'call','selector':'#search','fragment':'search-modal.inc','parent':'h'}]
            analyze(front,{'sources':{},'pages':{'index.html':{'regions':regs}}},root/'review')
            generate(root/'review',{},root/'out')
            self.assertEqual((root/'out/index.bc').read_text().count('core="call"'),0)
            header=(root/'out/index.bc').read_text();self.assertFalse((root/'out/header.inc').exists())
            self.assertIn('<nav>Menu</nav>',header);self.assertIn('id="search"',header);self.assertNotIn('core="call"',header)
            self.assertFalse((root/'out/menu.inc').exists());self.assertFalse((root/'out/search-modal.inc').exists())
    def test_nonadjacent_legacy_menu_requires_review(self):
        from project_workflow import normalize_plan
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'index.html').write_text('<header></header><main></main><nav></nav>')
            with self.assertRaisesRegex(ValueError,'non-adjacent'):
                normalize_plan(p,{'sources':{},'pages':{'index.html':{'regions':[{'id':'h','kind':'call','selector':'header','fragment':'header.inc'},{'id':'m','kind':'call','selector':'nav','fragment':'menu.inc'}]}}})
if __name__=='__main__':unittest.main()
