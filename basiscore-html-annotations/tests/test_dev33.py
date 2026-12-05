import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from dev32_policy import seo
from dev33_seo import SOURCE,PRINT,verify_open_graph
from bs4 import BeautifulSoup
class OpenGraph(unittest.TestCase):
    def test_all_page_types(self):
        for kind in ('single','list','show'):
            for lid in (1,2):
                with self.subTest(kind=kind,lid=lid):
                    body='<!DOCTYPE html><html><head><title>X</title><meta property="og:title" content="old"><meta name="OG:image" content="old"><meta name="twitter:card" content="summary"><meta name="robots" content="index"></head><body></body></html>'
                    code=seo(body,{'kind':kind,'lid':lid,**({'request':'product','jsonLd':True} if kind=='show' else {'role':'other'} if kind=='single' else {})},{})
                    verify_open_graph({'a.bc':code},['a.bc'])
                    self.assertLess(code.index(SOURCE),code.index('<!DOCTYPE html>'))
                    self.assertIn(PRINT,code);self.assertIn('twitter:card',code);self.assertIn('name="robots"',code);self.assertNotIn('content="old"',code)
                    self.assertIn('urlid="[##cms.seo.urlid##]"',code)
    def test_existing_identical_wiring_is_migrated(self):
        body=SOURCE+'\n'+SOURCE+'\n<!DOCTYPE html><html><head>'+PRINT+PRINT+'</head><body></body></html>'
        code=seo(body,{'kind':'single','lid':1,'role':'other'},{})
        verify_open_graph({'a.bc':code},['a.bc']);self.assertEqual(code.count(SOURCE),1);self.assertEqual(code.count(PRINT),1)
    def test_conflicting_existing_wiring_blocks(self):
        body=SOURCE.replace('request="taglist"','request="other"')+'<html><head></head></html>'
        with self.assertRaisesRegex(ValueError,'conflicts'):seo(body,{'kind':'single','lid':1,'role':'other'},{})
    def test_include_duplicate_rejected(self):
        code=seo('<html><head><basis core="call" file="head.inc" /></head></html>',{'kind':'single','lid':1,'role':'other'},{})
        with self.assertRaisesRegex(ValueError,'shared INC'):verify_open_graph({'a.bc':code,'head.inc':'<meta property="og:image" content="x" />'},['a.bc'])
    def test_missing_renderer_rejected(self):
        code=seo('<html><head></head></html>',{'kind':'single','lid':1,'role':'other'},{})
        with self.assertRaisesRegex(ValueError,'renderer'):verify_open_graph({'a.bc':code.replace(PRINT,'')},['a.bc'])
