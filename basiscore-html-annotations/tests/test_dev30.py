import sys,tempfile,unittest,json,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from test_dev29 import run,doc,dyn
from project_workflow import analyze,generate
from bs4 import BeautifulSoup
from semantic_coverage import candidates
F=Path(__file__).parent/'fixtures/dev30'
def raw(name):return (F/(name+'.html')).read_text()
def source(page,content,purpose='list',**kw):return {'scope':page,'content':content,'purpose':purpose,**kw}
def parse(out,n):return BeautifulSoup((out/n).read_text(),'html.parser')
class Dev30(unittest.TestCase):
    def test_real_hover_and_delay(self):
        markup=doc('<ul>'+raw('product-card')+'</ul>');sid='products';p='product-list.html';s={sid:source(p,'product',categoryId=123,imageSize=[462,462])}
        r=dyn('card','li',sid,[{'selector':'a','attr':'href','template':'/@link'},{'selector':'a > span:last-child','field':'title'}],imagePair={'main':'img.curtain-media','alternate':'img:not(.curtain-media)','review':'Hover opacity replaces the main content image, both belong to record.'},rowAttributes=[{'selector':':self','attr':'data-delay','template':'@rownumber0','review':'Owner approved row-dependent delay; JS accepts numeric delay.'}])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);out=run(root,{p:(markup,{'regions':[r]})},s,{})
            code=(out/'product-list.bc').read_text();self.assertIn('src="/@type_159"',code);self.assertIn('src="/@00462X00462prp"',code);self.assertIn('data-delay="@rownumber0"',code);self.assertIn('typeid="159"',code);self.assertIn('size="462X462"',code);self.assertIn('--i:7',code);self.assertEqual(code.count('alt="@title"'),2)
            self.assertEqual(sum(x['kind']=='alternate-image-candidate' for x in candidates(markup)),2)
    def test_real_featured_and_rest_one_source(self):
        p='blog-list.html';markup=doc(raw('blog-featured'));s={'arc':source(p,'article',categoryQuery=True, image=True,propertyids=[7245,7249])};soup=BeautifulSoup(markup,'html.parser');count=len(soup.select('ul > li'))
        a=dyn('featured','article[data-featured]','arc',[{'selector':'a img','attr':'src','template':'/@type_159'},{'selector':'time > span','field':'prp_7249'},{'selector':'p > span.lg\\:hidden','field':'prp_7245'},{'selector':'p > span.max-lg\\:hidden','field':'prp_7245'}])
        b={'id':'rest','kind':'dynamic','selector':'ul','source':'arc','faces':[{'selector':'li:nth-child(1)','mocks':[f'li:nth-child({i})' for i in range(2,count+1)],'bindings':[{'selector':'a img','attr':'src','template':'/@type_159'},{'selector':'p','field':'prp_7245'}]}]}
        with tempfile.TemporaryDirectory() as d:
            out=run(Path(d),{p:(markup,{'regions':[a,b],'featuredLists':[{'featured':'featured','rest':'rest'}]})},s,{})
            code=(out/'blog-list.bc').read_text();self.assertEqual(code.count('<member '),1);self.assertIn('filter="rownumber=1"',code);self.assertIn('filter="rownumber&gt;1"',code);self.assertEqual(code.count('datamembername="db.arc"'),2)
    def search_plan(self,p,markup):
        sources={};rs=[];soup=BeautifulSoup(markup,'html.parser')
        for label,content in [('sr-products','product'),('sr-articles','article'),('sr-projects','project')]:
            sel=f'section[aria-labelledby="{label}"]';n=soup.select_one(sel);count=len(n.select('.swiper-wrapper > div'));sid=label
            sources[sid]=source(p,content,'search',categoryId=123,image=True,**({'mid':19} if content=='project' else {}));rs.append({'id':sid,'kind':'dynamic','selector':sel,'source':sid,'faces':[{'selector':'.swiper-wrapper > div:nth-child(1)','mocks':[f'.swiper-wrapper > div:nth-child({i})' for i in range(2,count+1)],'bindings':[{'selector':'a','attr':'href','template':'/@link'}]}]})
        return sources,rs
    def test_search_existing_and_missing_message(self):
        p='search.html'
        for existing in (False,True):
            markup=doc('<main>'+('<p data-empty hidden class="text-center">No results</p>' if existing else '')+raw('search-sections')+'</main>');s,rs=self.search_plan(p,markup)
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);out=run(root,{p:(markup,{'regions':rs})},s,{})
                tree=parse(out,'search.bc');g=tree.find('basis',core='group');self.assertEqual(g['if'].count('RowNumber'),3);self.assertEqual(g['if'].count(' and '),2);self.assertEqual(len(tree.find_all('member')),3);self.assertEqual(len(tree.select('basis[core=print] layout section')),3);self.assertFalse(g.p.has_attr('hidden'));self.assertEqual((root/'front'/p).read_text(),markup)
    def test_search_correct_incomplete_existing_group(self):
        p='search.html';markup=doc('<main><p id="empty" hidden>Nothing</p>'+raw('search-sections')+'</main>');s,rs=self.search_plan(p,markup);rs.append({'id':'empty','kind':'dynamic','command':'group','selector':'#empty','emptySources':['sr-products']})
        with tempfile.TemporaryDirectory() as d:
            out=run(Path(d),{p:(markup,{'regions':rs})},s,{});g=parse(out,'search.bc').find('basis',core='group');self.assertEqual(g['if'].count('RowNumber'),3)
    def test_independent_sidebar_fallbacks(self):
        p='blog-show.html';markup=doc(raw('blog-sidebar'));rs=[];s={};pairs=[];soup=BeautifulSoup(markup,'html.parser')
        for c in ('product','article'):
            sid='rel-'+c;sel=f'section[aria-labelledby="rel-{c}s"] ul';n=soup.select_one(sel);count=len(n.select('li'));s[sid]=source(p,'article','related',current=True,destination=c,image=True);rs.append({'id':sid,'kind':'dynamic','selector':sel,'source':sid,'faces':[{'selector':'li:nth-child(1)','mocks':[f'li:nth-child({i})' for i in range(2,count+1)],'bindings':[{'selector':'a > img','attr':'src','template':'/@type_159'},{'selector':'a','attr':'href','template':'/@link'}]}]});pairs.append({'region':sid,'source':'fallback-'+c,'categoryKey':c+'.fallback','count':3,'designReview':'Two-column article sidebar; preserve title, wrapper and card.'})
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);out=run(root,{p:(markup,{'regions':rs,'sidebarFallbacks':pairs})},s,{'article.fallback':111,'product.fallback':222});tree=parse(out,'blog-show.bc');gs=tree.find_all('basis',core='group');self.assertEqual(len(gs),2);self.assertTrue(all(g['if'].count('RowNumber')==1 and ' and ' not in g['if'] for g in gs));self.assertEqual({x['blgid'] for x in tree.find_all('member',blgid=True)},{'221','222'});self.assertEqual(len(tree.find_all('member')),4);self.assertEqual(set(json.loads((root/'review/project-requirements.json').read_text())['required']),{'article.fallback','product.fallback'})
    def test_real_video_full_wrapper_and_same_media_db(self):
        p='blog-show.html';markup=doc('<div id="photo"><img src="x.jpg"></div><div id="movie">'+raw('blog-video')+'</div>');s={'gallery':source(p,'article','media',current=True,mediaKind='image')};rs=[dyn('photo','#photo','gallery',[{'selector':'img','attr':'src','template':'/@largeIMG'}])]
        with tempfile.TemporaryDirectory() as d:
            out=run(Path(d),{p:(markup,{'regions':rs,'articleVideos':[{'id':'video','selector':'#movie','source':'video','labelFromName':True}]})},s,{})
            tree=parse(out,'blog-show.bc');media=tree.find_all('basis',source='media');self.assertEqual(len(media),1);self.assertEqual({x['format'] for x in media[0].find_all('member')},{'3','4'});self.assertEqual(tree.video.source['src'],'/@largeIMG');self.assertEqual(tree.video['aria-label'],'@name');self.assertIsNotNone(tree.video.find_parent('face'));self.assertIsNotNone(tree.video.find_parent('face').select_one('button'));self.assertIn('poster-video.png',str(tree))
    def test_body_paired_rows_and_mixed_template(self):
        p='blog-show.html';markup=doc('<div id="block4"><h2>Heading</h2><p>Body</p></div><div id="block3"><p>Heading Body</p></div><div id="mixed"><p><img src="icon.svg">Heading Body</p></div>');s={'text':source(p,'article','view',current=True,articleBody=True)};rs=[dyn('four','#block4','text',[{'selector':'h2','field':'text'},{'selector':'p','field':'largetext'}]),dyn('three','#block3','text',[{'selector':'p','textTemplate':'@text @largetext'}]),dyn('mixed','#mixed','text',[{'selector':'p','textTemplate':'@text @largetext','textIndex':0}])]
        for r,i in zip(rs,[4,3,2]):r['faces'][0]['filter']=f'rownumber={i}'
        with tempfile.TemporaryDirectory() as d:
            out=run(Path(d),{p:(markup,{'regions':rs})},s,{});tree=parse(out,'blog-show.bc');self.assertEqual(len(tree.find_all('member')),1);self.assertIn('where typeid=250',tree.member['postsql']);f=tree.find('face',filter='rownumber=4');self.assertEqual(f.h2.text,'@text');self.assertEqual(f.p.text,'@largetext');self.assertEqual(tree.find('face',filter='rownumber=3').p.text,'@text @largetext');self.assertIn('icon.svg',str(tree.find('face',filter='rownumber=2')))
    def test_navigation_missing_repair_only_if_convention_exists(self):
        a='product-list.html';b='product-show.html';nav='<ol class="paging"><li><a href="/">Home</a></li><li>|</li><li><a href="#">Category</a></li><li>|</li></ol>';sources={'l':source(a,'product','category_breadcrumb'),'s':source(b,'product','navigation'),'v':source(b,'product','view',current=True)}
        macro={'id':'nav','mode':'list','source':'l','first':'ol > li:nth-child(3)','separator':'ol > li:nth-child(4)','lastCategoryMock':'ol > li:nth-child(4)'};show={**macro,'mode':'show','source':'s','viewSource':'v','title':'ol > li:nth-child(5)'};repair={'referencePage':a,'designReview':'Existing site breadcrumb, add missing show path before title.','before':'h1','html':nav.replace('</ol>','<li aria-current="page">Object</li></ol>')}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);out=run(root,{a:(doc(nav),{'regions':[],'pageType':'list','breadcrumbs':[macro]}),b:(doc('<h1>Object</h1>'),{'regions':[],'pageType':'show','breadcrumbs':[show],'navigationRepair':repair})},sources,{'product.navigation.root':123});self.assertIn('aria-current="page">@answer', (out/'product-show.bc').read_text());self.assertIn('parentcatid &lt;&gt; 123',(out/'product-list.bc').read_text());self.assertEqual((root/'front'/b).read_text(),doc('<h1>Object</h1>'))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'No existing site breadcrumb'):
                run(Path(d),{b:(doc('<h1>Object</h1>'),{'regions':[],'pageType':'show','breadcrumbs':[show],'navigationRepair':repair})},{k:v for k,v in sources.items() if k!='l'},{})
    def test_no_navigation_site_keeps_none(self):
        with tempfile.TemporaryDirectory() as d:
            out=run(Path(d),{'product-list.html':(doc('<h1>Products</h1>'),{'regions':[],'pageType':'list'})},{},{});self.assertNotIn('navigation',(out/'product-list.bc').read_text())
    def test_real_incomplete_blog_navigation_preserves_design(self):
        a='blog-list.html';b='blog-show.html';existing='<ol class="other-design"><li>Home</li><li>|</li><li><a href="#">Blog</a></li><li>|</li></ol>';s={'l':source(a,'article','category_breadcrumb'),'n':source(b,'article','navigation'),'v':source(b,'article','view',current=True)}
        macro={'id':'nav','mode':'list','source':'l','first':'ol > li:nth-child(3)','separator':'ol > li:nth-child(4)','lastCategoryMock':'ol > li:nth-child(4)'};show={**macro,'mode':'show','source':'n','viewSource':'v','title':'ol > li:nth-child(5)'};repair={'referencePage':a,'designReview':'Keep original mobile breadcrumb class and slash separator; append missing title only.','appendTo':'ol','html':'<li aria-hidden="true">/</li><li aria-current="page">Article title</li>'}
        with tempfile.TemporaryDirectory() as d:
            out=run(Path(d),{a:(doc(existing),{'regions':[],'breadcrumbs':[macro]}),b:(doc(raw('blog-breadcrumb')),{'regions':[],'pageType':'show','breadcrumbs':[show],'navigationRepair':repair})},s,{'article.navigation.root':123});tree=parse(out,'blog-show.bc');self.assertIn('gap-1.5',tree.ol['class']);self.assertEqual(len(tree.ol.select('[aria-current=page]')),1);self.assertEqual(tree.ol.select_one('[aria-current=page]').text,'@answer');self.assertIn('/',tree.ol.get_text())
    def test_only_one_content_image_keeps_decorative_image(self):
        p='product-list.html';markup=doc('<ul><li><a href="#"><img class="main" src="product.jpg"><img class="icon" src="decor.svg"></a></li></ul>');s={'p':source(p,'product',categoryId=123,imageSize=[462,462])};r=dyn('card','li','p',[{'selector':'img.main','attr':'src','template':'/@00462X00462prp'}]);
        with tempfile.TemporaryDirectory() as d:
            out=run(Path(d),{p:(markup,{'regions':[r]})},s,{});tree=parse(out,'product-list.bc');self.assertEqual(tree.select_one('img.icon')['src'],'decor.svg')
    def test_reject_unlearned_text_template(self):
        p='blog-show.html';markup=doc('<p>Text</p>');s={'text':source(p,'article','view',current=True,articleBody=True)};r=dyn('body','p','text',[{'selector':':self','textTemplate':'@text @invented'}]);
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'Unknown text template field'):run(Path(d),{p:(markup,{'regions':[r]})},s,{})
