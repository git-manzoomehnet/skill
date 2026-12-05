import sys,unittest,tempfile,json,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from dev32_policy import seo,prepare
from dev34_jsonld import OWNER_ID,QUERY_ID,source,verify_jsonld,SCRIPT
from run_project import manifest,verify
from bs4 import BeautifulSoup
BASE='<!DOCTYPE html><html><head><title>Old</title></head><body></body></html>'
class OwnerJsonLd(unittest.TestCase):
    def test_identity_by_semantics_and_language(self):
        for role in ('about','contact'):
            for lid in (1,2,3):
                meta={'kind':'single','role':role,'lid':lid}
                code=seo(BASE,meta,{})
                self.assertIn(source(lid,OWNER_ID),code); self.assertNotIn(QUERY_ID,code)
                self.assertLess(code.index(source(lid,OWNER_ID)),code.index('<!DOCTYPE html>'))
                self.assertIn('[##cms.seo.title##]',code)
                verify_jsonld({'unrelated-name.bc':code},{'unrelated-name.bc':meta})
    def test_show_uses_query(self):
        meta={'kind':'show','lid':2,'request':'product'}; code=seo(BASE,meta,{})
        self.assertIn(source(2,QUERY_ID),code); self.assertNotIn(OWNER_ID,code)
        verify_jsonld({'detail.bc':code},{'detail.bc':meta})
    def test_home_list_other_not_invented(self):
        for meta in ({'kind':'single','role':'home','lid':1},{'kind':'single','role':'other','lid':1},{'kind':'list','lid':1}):
            code=seo(BASE,meta,{});self.assertNotIn('request="json-ld"',code);self.assertNotIn(SCRIPT,code)
            raw=BASE.replace('</head>','<script type="application/ld+json">{"@type":"WebSite"}</script></head>')
            self.assertIn('{"@type":"WebSite"}',seo(raw,meta,{}))
    def test_role_required_and_no_manual_id_or_disable(self):
        for meta in ({'kind':'single','lid':1},{'kind':'single','role':'about','lid':1,'jsonLd':False},{'kind':'single','role':'contact','lid':1,'jsonLdId':123},{'kind':'list','role':'about','lid':1}):
            with self.assertRaises(ValueError):seo(BASE,meta,{})
    def test_existing_owner_source_deduplicates(self):
        meta={'kind':'single','role':'about','lid':1}
        raw=source(1,OWNER_ID,'json')+'\n'+BASE.replace('</head>',SCRIPT.replace('bcjson','json')*2+'</head>')
        code=seo(raw,meta,{});self.assertEqual(code.count('request="json-ld"'),1);self.assertEqual(code.count(SCRIPT),1)
        verify_jsonld({'a.bc':code},{'a.bc':meta})
    def test_static_replacement_requires_review(self):
        meta={'kind':'single','role':'contact','lid':1};raw=BASE.replace('</head>','<script type="application/ld+json">{}</script></head>')
        with self.assertRaisesRegex(ValueError,'needs review'):seo(raw,meta,{})
        code=seo(raw,{**meta,'replaceJsonLd':True},{})
        verify_jsonld({'a.bc':code},{'a.bc':meta})
    def test_bad_source_and_duplicate_rejected(self):
        meta={'kind':'single','role':'about','lid':1};code=seo(BASE,meta,{})
        for invalid in (code.replace(OWNER_ID,QUERY_ID),code.replace(SCRIPT,''),code.replace(SCRIPT,SCRIPT*2)):
            with self.assertRaises(ValueError):verify_jsonld({'a.bc':invalid},{'a.bc':meta})
        with self.assertRaisesRegex(ValueError,'Conflicting'):seo(source(1,QUERY_ID)+BASE,meta,{})
        code=code.replace('</head>','<basis core="call" file="head.inc" /></head>')
        with self.assertRaisesRegex(ValueError,'shared INC'):verify_jsonld({'a.bc':code,'head.inc':SCRIPT},{'a.bc':meta})
    def test_cli_about_contact_and_verify_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);front=root/'front';front.mkdir();pages={}
            for name,role in [('company-profile.html','about'),('get-in-touch.html','contact')]:
                (front/name).write_text(BASE,encoding='utf-8');pages[name]={'regions':[],'forms':[],'seo':{'kind':'single','role':role,'lid':1}}
            (root/'plan.json').write_text(json.dumps({'pages':pages,'sources':{},'dev32':{}}));(root/'answers.json').write_text('{}')
            cli=Path(__file__).resolve().parents[1]/'scripts/run_project.py'
            def run(*args):subprocess.run([sys.executable,str(cli),*map(str,args)],check=True,capture_output=True)
            run('analyze',front,root/'plan.json',root/'review');req=json.loads((root/'review/project-requirements.json').read_text());self.assertEqual(req['required'],{})
            run('convert',root/'review',root/'answers.json',root/'out');run('verify',root/'out')
            out=root/'out';p=out/'company-profile.bc';p.write_text(p.read_text().replace(OWNER_ID,QUERY_ID));manifest(out)
            with self.assertRaisesRegex(ValueError,'wrong identity'):verify(out)
