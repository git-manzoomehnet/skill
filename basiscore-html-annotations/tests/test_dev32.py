import sys,tempfile,unittest,json,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from dev32_policy import apply,prepare,render_form,extract_assets,CANONICAL
from project_contract import compile_sources
from project_workflow import analyze,generate
from run_project import manifest,verify
from bs4 import BeautifulSoup
from xml.etree import ElementTree as ET
URL='/schema/domainform/11111111-1111-1111-1111-111111111111/22222222-2222-2222-2222-222222222222/fa/demo'
FORM='<form id="contact" class="form" novalidate><div class="field"><label>Name</label><input name="name" required></div><div class="field"><label for="cap">Captcha</label><div class="captcha"><img src="mock.svg"><input type="hidden" name="captchaid" value=""><button type="button" class="captcha__refresh" data-captcha-refresh><svg><path d="M0 0"/></svg></button><input id="cap" name="captcha" required></div></div><button type="submit" class="btn"><img src="arrow.svg">Send</button></form>'
class Dev32(unittest.TestCase):
    def test_form_xml_and_names(self):
        n=BeautifulSoup(FORM,'html.parser').form
        code=render_form(n,{'number':3,'captcha':True,'layout':{'cols':1}},URL)
        ET.fromstring(code);self.assertIn('&amp;captcha=',code);self.assertIn('demo.data3',code);self.assertIn('captcha3.code3',code);self.assertIn('data-btn-add3=""',code);self.assertNotIn('name="name"',code);self.assertIn('class="btn"',code);self.assertIn('src="/@captcha@"',code)
        with self.assertRaisesRegex(ValueError,'schema URL'):render_form(n,{'number':3,'captcha':True},'fake')
    def test_full_workflow(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);front=root/'front';front.mkdir();pages={}
            for name,kind in [('a.html','single'),('b.html','list'),('c.html','show')]:
                (front/name).write_text('<html><head><title>Old</title><link rel="stylesheet" href="a.css"><link rel="stylesheet" href="b.css"></head><body><header>Common</header><main>Page</main><footer>Footer</footer>'+FORM+'<script src="a.js" defer></script><script src="bc.js" defer></script></body></html>')
                regions=[{'id':k,'kind':'call','selector':k,'fragment':k+'.inc'} for k in ('header','footer')]
                regions.append({'id':'form','kind':'call','selector':'#contact','fragment':'form.inc'})
                pages[name]={'regions':regions,'seo':{'kind':kind,'lid':2,**({'request':'product'} if kind=='show' else {'role':'other'} if kind=='single' else {})},'forms':[{'selector':'#contact','mode':'schema','key':'contact'}]}
            plan={'sources':{},'pages':pages,'dev32':{'formRuntime':{'renderSrc':'a.js','submitSrc':'a.js','runtimeSrc':'bc.js','hostEvidence':'synthetic fixture','styleReview':'fixture','listenerReview':'fixture'},'forms':{'contact':{'scope':'form.inc','selector':'#contact','number':1,'schemaKey':'schema.contact','captcha':True,'layout':{'cols':1}}}}}
            analyze(front,plan,root/'review');req=json.loads((root/'review/project-requirements.json').read_text());self.assertEqual(req['required']['schema.contact']['kind'],'schema_url')
            generate(root/'review',{'schema.contact':URL},root/'out');out=root/'out';manifest(out);self.assertEqual(verify(out),8)
            for name in ('a','b','c'):
                code=(out/(name+'.bc')).read_text();self.assertIn(CANONICAL,code);self.assertIn('file="header.inc" pageindex=',code);self.assertEqual(code.count('lid="2"'),5 if name=='a' else 6 if name=='b' else 7)
                self.assertNotIn('<header>',code);self.assertNotIn('href="a.css"',code)
            self.assertIn('[##cms.query.catid##]',(out/'b.bc').read_text());self.assertIn('[##cms.query.id##]',(out/'c.bc').read_text());self.assertIn('[##bcjson.json.Column1##]',(out/'c.bc').read_text());self.assertIn('src="/a.js" defer',(out/'script.inc').read_text());self.assertIn('db.schema1',(out/'form.inc').read_text());(out/'footer.inc').unlink()
            with self.assertRaisesRegex(ValueError,'Delivery missing'):verify(out)
    def test_shared_header_cannot_be_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);pages={}
            for n in ('a.html','b.html'):
                (root/n).write_text('<html><head></head><body><header>Shared</header></body></html>');pages[n]={'regions':[],'seo':{'kind':'single','lid':1,'role':'other'}}
            with self.assertRaisesRegex(ValueError,'Shared header'):prepare(root,{'pages':pages,'sources':{},'dev32':{}})
    def test_interleaving_no_reorder(self):
        outputs={'a.html':'<html><head><link rel="stylesheet" href="a.css"><link rel="stylesheet" href="only.css"><link rel="stylesheet" href="b.css"></head></html>','b.html':'<html><head><link rel="stylesheet" href="a.css"><link rel="stylesheet" href="b.css"></head></html>'};old=copy.deepcopy(outputs)
        self.assertEqual(extract_assets(outputs,list(outputs),'style')['status'],'blocked');self.assertEqual(outputs,old)
    def test_pageno_explicit(self):
        s={'scope':'a.html','purpose':'list','content':'product','categoryQuery':True,'limit':'pagination','columns':3,'pageNo':'[##cms.query.pageno|1##]'}
        b,p=compile_sources({'a':s},{});self.assertEqual(b['a']['member']['perpage'],'12');self.assertEqual(b['a']['member']['pageno'],s['pageNo'])
    def test_show_fixed_id_and_missing_form_decision(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'a.html').write_text('<html><body>'+FORM+'</body></html>');p={'pages':{'a.html':{'regions':[],'seo':{'kind':'show','lid':1,'request':'product','objectId':1}}},'sources':{},'dev32':{}}
            with self.assertRaisesRegex(ValueError,'query.id'):prepare(root,p)
            del p['pages']['a.html']['seo']['objectId']
            with self.assertRaisesRegex(ValueError,'All forms'):prepare(root,p)
