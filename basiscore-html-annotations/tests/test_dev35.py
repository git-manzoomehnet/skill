"""Owner-example regression: strict CLI, real outputs, distinct native comment protocol."""
import copy,json,os,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/'tests/fixtures/dev35'
sys.path.insert(0,str(ROOT/'scripts'))
from dev35_server import PAGE_NO, ADD, CAPTCHA_ENDPOINT, comment_markup, paging_markup, prepare, verify as verify_modules, SCRIPT_PATH
from run_project import verify,manifest
from project_workflow import analyze,generate
from project_scan import scan

def load_plan():return json.loads((FIX/'plan.json').read_text())
def snapshot(path):return {p.relative_to(path).as_posix():p.read_bytes() for p in path.rglob('*') if p.is_file()}

class PagingComments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.base=Path(cls.tmp.name);cls.review=cls.base/'review';cls.out=cls.base/'output'
        def cli(*args,seed='17'):
            subprocess.run([sys.executable,str(ROOT/'scripts/run_project.py'),*map(str,args)],env={**os.environ,'PYTHONHASHSEED':seed},check=True,capture_output=True)
        cls.cli=staticmethod(cli)
        cli('analyze',FIX/'front',FIX/'plan.json',cls.review);cli('convert',cls.review,FIX/'answers.json',cls.out);cli('verify',cls.out)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_strict_cli_golden_and_reproducibility(self):
        r=self.base/'review2';o=self.base/'output2';self.cli('analyze',FIX/'front',FIX/'plan.json',r,seed='73');self.cli('convert',r,FIX/'answers.json',o,seed='73');self.cli('verify',o)
        self.assertEqual(snapshot(r),snapshot(self.review));self.assertEqual(snapshot(o),snapshot(self.out));self.assertEqual(snapshot(o),snapshot(FIX/'expected'))
    def test_annotation_and_scan(self):
        s=scan(FIX/'front');self.assertTrue(any(x['kind']=='paging' for x in s['pages']['products.html']['serverModuleCandidates']));self.assertTrue(any(x['kind']=='comments' for x in s['pages']['product.html']['serverModuleCandidates']))
        a=(self.review/'product.html').read_text();p=(self.review/'products.html').read_text()
        for marker in ('data-bc-module="comments"','data-bc-module-form="comment"','data-bc-module-role="comment-level1"','data-bc-module-role="comment-level2"','data-bc-module-binding="@username"'):self.assertIn(marker,a)
        self.assertIn('data-bc-module-role="paging-active"',p);self.assertTrue((self.review/'dev35-review.json').exists())
        self.assertNotIn('data-bc-module=',(self.out/'products.bc').read_text());self.assertNotIn('data-bc-module-form=',(self.out/'product.bc').read_text())
    def test_parent_member_and_route(self):
        s=BeautifulSoup((self.out/'products.bc').read_text(),'html.parser');m=s.find('member',request='paging');pm=m.parent.find('member',attrs={'name':m['parentname']});self.assertEqual(m['perpage'],'20');self.assertEqual(m['perpage'],pm['perpage']);self.assertEqual(m['pageno'],PAGE_NO);self.assertEqual(pm['pageno'],PAGE_NO);self.assertEqual(m['count'],'3')
        self.assertEqual({a['href'] for a in s.find_all('a',href=True) if '@page' in a['href']},{'?pageno=@page','?catid=[##cms.query.catid##]&pageno=@page'})
        self.assertEqual(len(s.select('li.active a[aria-current=page]')),2);self.assertEqual(len(s.select('li.mock')),0);self.assertIn('viewBox=',(self.out/'products.bc').read_text())
        self.assertNotIn('noindex',(self.out/'products.bc').read_text())
    def test_comments_separate_from_schema_and_seo(self):
        s=BeautifulSoup((self.out/'product.bc').read_text(),'html.parser');form=s.select_one('form[data-comment-form]');self.assertEqual(form['action'],'/add-comment.bc');self.assertEqual(form.find('input',attrs={'name':'mmmm'})['value'],'20');self.assertEqual(form.find('input',attrs={'name':'usedforid'})['value'],'[##cms.query.id##]');self.assertEqual(form.find('input',attrs={'name':'userid'})['value'],'0');self.assertIsNone(form.find('basis',core='schema'))
        self.assertEqual(form.find('img')['width'],'100');self.assertEqual(form.find('img')['height'],'40');self.assertEqual(form.find('textarea')['name'],'comment');self.assertEqual(s.find('basis',core='view',datamembername='bccomment.list').find('face',level='2').get_text(strip=True),'@username@comment')
        self.assertIn('db.schema1',(self.out/'footer.inc').read_text());self.assertEqual((self.out/'captcha.bc').read_text(),CAPTCHA_ENDPOINT);self.assertEqual((self.out/'add-comment.bc').read_text(),ADD)
        self.assertNotIn('rel="canonical"',ADD);self.assertNotIn('<html',CAPTCHA_ENDPOINT);self.assertTrue((self.out/SCRIPT_PATH).exists());self.assertNotIn('basis-comments.js',(self.out/'index.bc').read_text());self.assertNotIn('نمونه کامنت',(self.out/'product.bc').read_text())
        self.assertEqual(set(json.loads((self.review/'project-requirements.json').read_text())['required']),{'forms.contact.schemaUrl'})
    def test_missing_or_changed_artifacts_rejected_even_rehashed(self):
        for filename,edit in [('captcha.bc',None),('add-comment.bc',lambda s:s.replace('userid="0"','userid="123"')),('products.bc',lambda s:s.replace('parentname="products"','parentname="wrong"')),('product.bc',lambda s:s.replace('request="listcomment"','request="anything"')),(SCRIPT_PATH,lambda s:s+'\n// changed')]:
            with self.subTest(filename=filename),tempfile.TemporaryDirectory() as d:
                o=Path(d)/'copy';shutil.copytree(self.out,o);p=o/filename
                if edit is None:p.unlink()
                else:p.write_text(edit(p.read_text()))
                manifest(o)
                with self.assertRaises((ValueError,FileNotFoundError)):verify(o)
    def test_unreviewed_paging_and_wrong_form_mode_rejected(self):
        for case in ('no-paging','no-comments','static-comments','wrong-source'):
            p=load_plan()
            if case=='no-paging':p['pages']['products.html'].pop('paging')
            elif case=='no-comments':p['pages']['product.html'].pop('comments')
            elif case=='static-comments':p['pages']['product.html']['forms'][-1].update(mode='static',reason='wrong')
            else:p['pages']['products.html']['paging']['source']='product'
            with self.subTest(case=case),tempfile.TemporaryDirectory() as d:
                with self.assertRaises(ValueError):analyze(FIX/'front',p,Path(d)/'review')
    def test_full_empty_design_variant(self):
        p=load_plan()['pages']['product.html']['comments'];s=BeautifulSoup((FIX/'front/product.html').read_text(),'html.parser');r=s.select_one('#comments');e=r.select_one('.empty-comments');e.extract();r.select_one('.comment-list').insert_after(e);p['emptyLayout']=True
        out=BeautifulSoup(comment_markup(r,p,20),'html.parser');v=out.find('basis',core='view');self.assertIn('comment-list',str(v.layout));self.assertIn('@child',v.layout.get_text());self.assertIn('empty-comments',str(v.find('else-layout')))
    def test_extra_field_review_and_authentication_not_guessed(self):
        p=load_plan()['pages']['product.html']['comments'];s=BeautifulSoup((FIX/'front/product.html').read_text(),'html.parser');r=s.select_one('#comments');r.form.append(BeautifulSoup('<input name="data"/>','html.parser').input)
        with self.assertRaisesRegex(ValueError,'persistence'):comment_markup(r,p,20)
        p['extraFieldsReview']='Preserve optional data field; no persistence contract';self.assertIn('name="data"',comment_markup(r,p,20))
        plan=load_plan();plan['pages']['product.html']['comments']['identity']='authenticated'
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'Authenticated'):analyze(FIX/'front',plan,Path(d)/'r')
    def test_clean_id_rename_updates_label_and_blocks_css_dependency(self):
        p=load_plan();c=p['pages']['product.html']['comments'];c.update(idRenames={'security-code':'comment-captcha-code'},renameReview='Reviewed original selectors')
        s=BeautifulSoup((FIX/'front/product.html').read_text(),'html.parser');r=s.select_one('#comments');o=BeautifulSoup(comment_markup(r,c,20),'html.parser');self.assertTrue(o.select_one('#comment-captcha-code'))
        with tempfile.TemporaryDirectory() as d:
            fr=Path(d)/'front';shutil.copytree(FIX/'front',fr);(fr/'style.css').write_text('#security-code {color:red}')
            with self.assertRaisesRegex(ValueError,'CSS/JS'):analyze(fr,p,Path(d)/'r')
    def test_no_paging_or_comment_when_design_absent(self):
        self.assertFalse((self.out/'index.bc').read_text().find('request="paging"')>=0);self.assertFalse((self.out/'index.bc').read_text().find('request="listcomment"')>=0)

if __name__=='__main__':unittest.main()
