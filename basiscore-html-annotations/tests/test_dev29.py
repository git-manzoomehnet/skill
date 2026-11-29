import sys,tempfile,json,unittest,re,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from project_workflow import analyze,generate
from project_contract import compile_sources,requirements
from dev29_policy import compress
from semantic_coverage import candidates,audit
from bs4 import BeautifulSoup
F=Path(__file__).parent/'fixtures/dev29'
def fixture(name):return (F/('demo-'+name+'.html')).read_text()
def doc(body):return '<!doctype html><html><body>'+body+'</body></html>'
def dyn(id,sel,src,bind,**kw):return {'id':id,'kind':'dynamic','selector':sel,'source':src,'faces':[{'selector':':self','bindings':bind}],**kw}
def run(root,pages,sources,answers):
    front=root/'front';front.mkdir()
    for n,(markup,_) in pages.items():(front/n).write_text(markup)
    plan={'sources':sources,'pages':{n:p for n,(_,p) in pages.items()}}
    analyze(front,plan,root/'review');generate(root/'review',answers,root/'out');return root/'out'
class Dev29(unittest.TestCase):
    def test_real_header_candidates_and_binding(self):
        raw=doc('<header>'+fixture('contact')+'</header>');cs=candidates(raw)
        self.assertEqual({c['kind'] for c in cs},{'phone','address','social'})
        self.assertEqual({c['social'] for c in cs if c['kind']=='social'},{'اینستاگرام','لینکدین'})
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src={'c':{'scope':'index.html','content':'company','purpose':'view','objectKey':'company'}}
            p={'regions':[],'contactScopes':[{'selector':'header','source':'c'}]}
            out=run(root,{'index.html':(raw,p)},src,{'company':123})
            code=(out/'index.bc').read_text();self.assertIn('typeid=244',code);self.assertIn('location.svg',code);self.assertIn('@answer',code);self.assertIn('اینستاگرام',code);self.assertIn('href="@largetext"',code)
            cov=json.loads((root/'review/semantic-coverage.json').read_text())['index.html'];self.assertEqual(sum(x['status']=='bound' for x in cov),3);self.assertEqual(sum(x['status']=='review' for x in cov),1)
    def test_real_service_mixed_and_mid(self):
        src={'s':{'scope':'index.html','content':'service','purpose':'list','categoryKey':'services','imageSize':[50,50],'contentIntro':True}}
        bind=[{'selector':'h3','field':'title','textIndex':0,'suffix':':'},{'selector':'h3 img','attr':'src','template':'/@00050X00050prp'},{'selector':'p','field':'content_intro'},{'selector':'a','attr':'href','template':'/@link'}]
        for mid,field,attr in [(1,'prp_7244','propertyid="7244"'),(19,'type_144','typeid="144,159"')]:
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);out=run(root,{'index.html':(doc(fixture('service')),{'regions':[dyn('services','article','s',bind)]})},src,{'services':123,'service.mid':mid});code=(out/'index.bc').read_text();self.assertIn('@title:',code);self.assertIn('@'+field,code);self.assertIn(attr,code);self.assertIn('left-vector.svg',code);self.assertNotIn('طراحی:',code)
    def test_project_date(self):
        raw=doc('<ul>'+fixture('project')+'</ul>');self.assertTrue(any(c['kind']=='date-candidate' and c['evidence']=='2024' for c in candidates(raw)))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src={'p':{'scope':'index.html','content':'project','purpose':'list','mid':19,'categoryId':123}}
            b=[{'selector':'a > span > span:nth-child(1)','field':'title'},{'selector':'a > span > span:nth-child(2)','field':'date'},{'selector':'a','attr':'aria-label','template':'@title @date'}]
            out=run(root,{'index.html':(raw,{'regions':[dyn('project','li','p',b)]})},src,{});code=(out/'index.bc').read_text();self.assertIn('aria-label="@title @date"',code);self.assertIn('>@date</span>',code)
    def test_compress_seven_and_active(self):
        for active,expected in [(False,['rownumber<8']),(True,['rownumber=1','rownumber>1 and rownumber<8'])]:
            html='<ul>'+''.join(f'<li class="{"active" if active and i==1 else "item"}">Item {i}</li>' for i in range(1,8))+'</ul>';root=BeautifulSoup(html,'html.parser').ul
            fs=[{'selector':f'li:nth-child({i})','filter':f'rownumber={i}','bindings':[{'selector':':self','field':'title'}]} for i in range(1,8)]
            self.assertEqual([f['filter'] for f in compress(root,fs)],expected)
    def test_navigation_list_show_shared_root(self):
        raw=doc(fixture('navigation'));sources={'l':{'scope':'product-list.html','content':'product','purpose':'category_breadcrumb'},'s':{'scope':'product-show.html','content':'product','purpose':'navigation'},'v':{'scope':'product-show.html','content':'product','purpose':'view','current':True}}
        b={'id':'nav','first':'ol > li:nth-child(3)','separator':'ol > li:nth-child(4)','mode':'list','source':'l','lastCategoryMock':'ol > li:nth-child(5)'}
        show={**b,'mode':'show','source':'s','lastCategoryMock':'ol > li:nth-child(4)','viewSource':'v','title':'ol > li:nth-child(5)'}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);out=run(root,{'product-list.html':(raw,{'regions':[],'breadcrumbs':[b]}),'product-show.html':(raw,{'regions':[],'breadcrumbs':[show]})},sources,{'product.navigation.root':123456})
            l=(out/'product-list.bc').read_text();s=(out/'product-show.bc').read_text();self.assertIn('request="navcatid"',l);self.assertIn('request="navigationcat"',s);self.assertIn('parentid="[##cms.query.catid##]"',l);self.assertIn('parentcatid &lt;&gt; 123456',l);self.assertIn('parentcatid &lt;&gt; 123456',s);self.assertNotIn('Demo Plus',l+s);self.assertIn('aria-current="page">@answer',s);self.assertNotIn('aria-current="page"',l);self.assertIn('</li><li aria-hidden="true">|</li></face>',l);self.assertEqual(set(json.loads((root/'review/project-requirements.json').read_text())['required']),{'product.navigation.root'})
    def test_relocate_and_dedup_with_exception(self):
        floating='<div id="float" class="fixed bottom-4"><a aria-label="تلگرام" href="#">Telegram</a></div>';footer='<footer><address>Address</address></footer>';review={k:'reviewed fixture' for k in ('css','js','parent','presence')}
        rs=[{'id':'footer','kind':'call','selector':'footer','fragment':'footer.inc'},dyn('address','address','f',[{'selector':':self','field':'answer'}],parent='footer'),{'id':'float','kind':'call','selector':'#float','fragment':'float.inc','relocateTo':'footer.inc','relocationReview':review},dyn('social','#float a','t',[{'selector':':self','field':'largetext','attr':'href'}],parent='float')];rs[-1]['faces'][0]['social']='تلگرام'
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src={k:{'scope':v,'content':'company','purpose':'view','objectKey':'company'} for k,v in [('f','footer.inc'),('t','float.inc')]};pages={n:(doc(footer+floating),{'regions':copy.deepcopy(rs)}) for n in ('index.html','about.html')};pages['404.html']=(doc(floating),{'regions':copy.deepcopy(rs[2:])})
            out=run(root,pages,src,{'company':123});f=(out/'footer.inc').read_text();self.assertIn('id="float"',f);self.assertEqual(f.count('core="dbsource"'),1);self.assertEqual(f.count('<member '),1);self.assertFalse((out/'float.inc').exists());self.assertIn('id="float"',(out/'404.bc').read_text());self.assertNotIn('id="float"',(out/'index.bc').read_text())

    def test_do_not_merge_different_animation(self):
        root=BeautifulSoup('<ul><li data-delay="0">One</li><li data-delay="120">Two</li></ul>','html.parser').ul
        fs=[{'selector':f'li:nth-child({i})','filter':f'rownumber={i}','bindings':[{'selector':':self','field':'title'}]} for i in (1,2)]
        self.assertEqual(len(compress(root,fs)),2)
    def test_mid_ambiguous_without_flag(self):
        s={'scope':'index.html','purpose':'list','content':'service','categoryId':123,'contentIntro':True}
        self.assertIn('service.mid',requirements({'s':s})['required'])
        with self.assertRaisesRegex(ValueError,'Missing project IDs'):compile_sources({'s':s},{})
