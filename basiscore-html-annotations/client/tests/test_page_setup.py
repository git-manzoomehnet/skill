"""Static tests of the client page setup (no browser). Run: python -m unittest discover -s client/tests -v"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from client_page_setup import PageSetupError, apply, check, extract_host, load_libraries, validate_host  # noqa: E402

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>t</title></head>
<body><basis core="print" run="atclient" datamembername="a.b"><face>@x@</face></basis></body></html>"""
HOST = {"settings": {"connection.web.shop": {"url": "/api", "verb": "POST"}, "default.dmnid": "1"}, "sources": {"a.b": [{"x": 1}]}}


class PageSetupTests(unittest.TestCase):
    def test_production_urls(self):
        libs = load_libraries("production")
        self.assertEqual(libs["alasql"], "https://cdn.basiscore.net/_js/alasql.min.js")
        self.assertEqual(libs["basiscore"], "https://basispanel.ir/asset/js/basiscore.2.39.7.js")
        self.assertEqual(load_libraries(), libs, "production is the default profile")

    def test_apply_puts_alasql_basiscore_host_before_body_end(self):
        html = apply(PAGE, HOST)
        self.assertEqual(check(html), [])
        i_sql = html.index("alasql.min.js")
        i_bc = html.index("basiscore.2.39.7.js")
        i_host = html.index("var host =")
        self.assertTrue(i_sql < i_bc < i_host)
        self.assertGreater(i_sql, html.index("</basis>"), "after the page content")
        self.assertTrue(html.rstrip().endswith("<!-- bc-client:page-setup:end -->\n</body></html>"))
        self.assertEqual(extract_host(html), HOST)

    def test_old_head_block_is_moved_to_body_end(self):
        libs = load_libraries()
        old = PAGE.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<!-- bc-client:page-setup:start -->\n<script>var host = {};</script>\n'
                           f'<script src="{libs["alasql"]}"></script>\n<script src="{libs["basiscore"]}"></script>\n<!-- bc-client:page-setup:end -->')
        self.assertIn("wrong order: AlaSQL, then BasisCore, then client settings", check(old))
        html = apply(old, HOST)
        self.assertEqual(check(html), [])
        self.assertEqual(html.count("bc-client:page-setup:start"), 1)
        self.assertLess(html.index("</head>"), html.index("var host ="))

    def test_binding_regex_is_a_regexp_literal(self):
        host = {"settings": {"default.dmnid": "1", "default.binding.regex": "/\\{##([^#]*)##\\}/"}}
        html = apply(PAGE.replace("@x@", "{##a.b.x|(0)##}"), host)
        self.assertIn('"default.binding.regex": /\\{##([^#]*)##\\}/', html)
        self.assertEqual(check(html), [])
        self.assertEqual(extract_host(html), host)
        self.assertTrue(any("[##" in p for p in check(apply(PAGE.replace("@x@", "[##a.b.x##]"), host))))
        self.assertTrue(validate_host({"settings": {"default.binding.regex": "{##"}}))

    def test_client_call_rules(self):
        call = '<basis core="call" run="atclient" file="header.html"></basis>'
        host = {"settings": {"default.dmnid": "1", "connection.web.callcommand": {"url": "./", "verb": "GET"}, "default.call.verb": "GET"}}
        self.assertEqual(check(apply(PAGE.replace("<body>", "<body>" + call), host)), [])
        self.assertTrue(any("pageindex" in p for p in check(apply(PAGE.replace("<body>", "<body>" + call.replace("></basis>", ' pageindex="1"></basis>')), host))))
        self.assertTrue(any("callcommand" in p for p in check(apply(PAGE.replace("<body>", "<body>" + call), HOST))))

    def test_after_call_scripts_may_use_bc(self):
        html = apply(PAGE.replace("</body>", '<script type="text/bc-after-call">$bc.setSource("a.b",[])</script></body>'), HOST)
        self.assertEqual(check(html), [])
        html = apply(PAGE.replace("</body>", '<script>$bc.setSource("a.b",[])</script></body>'), HOST)
        self.assertTrue(any("$bc before" in p for p in check(html)))

    def test_placeholder_dmnid_is_rejected(self):
        self.assertTrue(validate_host({"settings": {"default.dmnid": "__DMNID__"}}))

    def test_apply_is_idempotent(self):
        once = apply(PAGE, HOST)
        self.assertEqual(apply(once, HOST), once)
        changed = apply(once, {"sources": {}})
        self.assertEqual(changed.count("var host ="), 1)
        self.assertEqual(extract_host(changed), {"sources": {}})

    def test_missing_pieces_are_reported(self):
        probs = check(PAGE)
        self.assertEqual(len([p for p in probs if p.startswith("missing")]), 3)

    def test_wrong_order(self):
        libs = load_libraries()
        html = PAGE.replace("</body>", f'<script>var host = {{}};</script><script src="{libs["alasql"]}"></script><script src="{libs["basiscore"]}"></script></body>')
        self.assertIn("wrong order: AlaSQL, then BasisCore, then client settings", check(html))

    def test_basis_without_atclient(self):
        html = apply(PAGE.replace(' run="atclient"', ""), HOST)
        self.assertTrue(any('no run="atclient"' in p for p in check(html)))
        html = apply(PAGE.replace('run="atclient"', 'run="AtClient"'), HOST)
        self.assertEqual(check(html), [], "run value is case-insensitive")

    def test_host_rules(self):
        self.assertTrue(validate_host({"Settings": {}}))
        self.assertTrue(validate_host({"settings": {"default.source.verb": "get"}}))
        self.assertTrue(validate_host({"settings": {"connection.wbe.shop": "/x"}}))
        self.assertTrue(validate_host({"settings": {"default.dmnid": ""}}))
        self.assertTrue(validate_host({"sources": {"a.b": {"rows": []}}}))
        self.assertTrue(validate_host({"sources": {"a.b": {"data": [], "options": {"mergeType": "append"}}}}))
        self.assertEqual(validate_host(HOST), [])
        with self.assertRaises(PageSetupError):
            apply(PAGE, {"settings": {"default.source.verb": "get"}})

    def test_script_closing_tag_in_host_is_escaped(self):
        html = apply(PAGE, {"sources": {"a.b": [{"x": "</script><b>"}]}})
        self.assertEqual(check(html), [])
        self.assertEqual(extract_host(html)["sources"]["a.b"][0]["x"], "</script><b>")

    def test_no_body_end(self):
        with self.assertRaises(PageSetupError):
            apply("<p>x</p>", HOST)

    def test_every_runtime_case_has_a_command(self):
        cases = Path(__file__).resolve().parent / "runtime" / "cases"
        registry = json.loads((Path(__file__).resolve().parents[1] / "references" / "command-registry.json").read_text(encoding="utf-8"))
        covered = {json.loads((d / "case.json").read_text(encoding="utf-8"))["command"] for d in cases.iterdir() if d.is_dir()}
        self.assertEqual(covered, set(registry["commands"]), "one runtime case per registered client command")


if __name__ == "__main__":
    unittest.main()
