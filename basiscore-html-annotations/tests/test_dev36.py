"""Root URL policy is enforced on real converted BC/INC output, not preview."""
import json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from dev36_paths import apply,verify,normalize
from run_project import manifest,verify as verify_delivery

class RootURLPolicy(unittest.TestCase):
    def test_internal_urls_and_dynamic_fields(self):
        x={'index.bc':'<link href="css/template.css" rel="stylesheet"/><script src="js/main.js"></script><img src="@image" data-src="./images/a.png"/><a href="@link">Go</a><video poster="images/poster.jpg"><source src="video/a.mp4"/></video><form action="add-comment.bc"></form><a href="../contact.bc?x=1#here">Contact</a><img src="\\images\\b.png">'}
        audit=apply(x,{})
        for path in ('/css/template.css','/js/main.js','/@image','/images/a.png','/@link','/images/poster.jpg','/video/a.mp4','/add-comment.bc','/contact.bc?x=1#here','/images/b.png'):self.assertIn('"'+path+'"',x['index.bc'])
        self.assertEqual(audit['total'],10);self.assertEqual(apply(x,{})['total'],0)
    def test_preserve_complete_urls_and_non_path_navigation(self):
        source='''<a href="@largetext">social</a><a href="@answer">contact</a><a href="@prp_7247">external</a><a href="https://example.com/a">external</a><a href="//cdn.example.com/a">cdn</a><a href="mailto:a@example.com">email</a><a href="tel:+123">tel</a><a href="#section">anchor</a><a href="?pageno=@page">paging</a><a href="">empty</a><a href="javascript:void(0)">old js</a><img src="data:image/png;base64,abc"/><img src="[##cms.cms.cdn##]/images/logo.png"/><link href="https:[##cms.request.full-url##]" rel="canonical"/><basis core="call" file="header.inc"/><basis core="dbsource"><member link="product.bc"/></basis><div data-href="55935"></div>'''
        x={'header.inc':source};self.assertEqual(apply(x,{})['total'],0);self.assertEqual(x['header.inc'],source)
    def test_repair_wrong_full_url_prefix(self):
        x={'footer.inc':'<a href="/@largetext">X</a><a href="/@prp_7245">Y</a><img src="/[##cms.cms.cdn##]/images/x.png"/>'};apply(x,{'dev32':{'fullUrlBindings':{'@prp_7245':'confirmed full external URL'}}});self.assertEqual(x['footer.inc'],'<a href="@largetext">X</a><a href="@prp_7245">Y</a><img src="[##cms.cms.cdn##]/images/x.png"/>')
    def test_template_srcset_and_inline_style(self):
        x={'header.inc':'''<basis core="print"><face><script type="text/template"><img src="@type_159" srcset="images/a.jpg 1x, images/b.jpg 2x"/><a href='@link'>x</a></script></face></basis><div style="background:url(&quot;images/hero.jpg&quot;)"></div><img srcset="data:image/png;base64,abc 1x, img/b.png 2x"><svg><use xlink:href="#symbol"/></svg>'''}
        apply(x,{});s=x['header.inc'];self.assertIn('src="/@type_159"',s);self.assertIn('srcset="/images/a.jpg 1x, /images/b.jpg 2x"',s);self.assertIn("href='/@link'",s);self.assertIn('url(&quot;/images/hero.jpg&quot;)',s);self.assertIn('data:image/png;base64,abc 1x, /img/b.png 2x',s);self.assertIn('xlink:href="#symbol"',s)
    def test_no_rewrite_other_code_or_text(self):
        original='''<!-- <img src="a.png"> --><script>let x='<img src="x.png">';</script><style>.x {background:url(../img/a.png)}</style><p>href="a.bc"</p><div onclick="foo('images/a.png')" data-value="src=x" data-href="123" data-background="red" style="background:url(var(--x))"></div><basis core="call" file="header.inc"/>'''
        x={'index.bc':original};apply(x,{});self.assertEqual(x['index.bc'],original)
    def test_verifier_rejects_rehashed_relative_and_social(self):
        fixture=ROOT/'tests/fixtures/dev35/expected'
        for filename,old,new in [('style.inc','href="/css/base.css"','href="css/base.css"'),('script.inc','src="/js/forms.js"','src="js/forms.js"')]:
            with self.subTest(filename=filename),tempfile.TemporaryDirectory() as d:
                out=Path(d)/'out';shutil.copytree(fixture,out);p=out/filename;source=p.read_text();self.assertIn(old,source);p.write_text(source.replace(old,new));manifest(out)
                with self.assertRaisesRegex(ValueError,'URL policy violation'):verify_delivery(out)
        with self.assertRaisesRegex(ValueError,'URL policy violation'):verify({'footer.inc':'<a href="/@largetext">x</a>'})
    def test_reviewed_full_url_binding_evidence(self):
        with self.assertRaises(ValueError):apply({'a.bc':'<a href="@foo">x</a>'},{'dev32':{'fullUrlBindings':{'@foo':''}}})

if __name__=='__main__':unittest.main()
