# Client changelog

## client-v0.2.0-dev.1

- Page setup moved to the end of `<body>`: AlaSQL, BasisCore, then `var host` (the runtime reads
  `host` on load). BasisCore URL is now `https://basispanel.ir/asset/js/basiscore.2.39.7.js`.
- Host may hold a RegExp literal (`default.binding.regex: /\{##([^#]*)##\}/`); tokens are
  `{##…##}`. `check` parses it, rejects leftover `[##…##]`, `pageindex` on client Calls, a Call
  without `connection.web.callcommand`, placeholder dmnid, and a block that is not last in body.
- Host template with the fixed basispanel settings (apicms connection, callcommand, GET calls).
- New `references/CONVERSION.md` (static site to client pages: flat output, client Calls,
  `styles.html`/`scripts.html`, `text/bc-after-call` runner, reveal, manifests, asks) and
  `references/BASISPANEL_DATA.md` (mid, fixed typeids, real view columns, categories, related
  `blgid`, gallery, SEO/JSON-LD).
- New `assets/includes/` snippets: after-call runner, reveal, bcSafeHtml/bcSizedImages, active menu.
- PITFALLS: XML-parsed faces (always `text/template`), raw API HTML, digit-leading columns, field
  case, `|` in token fallback, `rownumber` before filter, table/select layouts.
- Static tests updated; all 21 runtime cases pass with the new order (local profile).

## client-v0.1.0-dev.1

- New separate `client/` part; shares only `SKILL.md` with the server part.
- Page setup: client settings JSON + AlaSQL + BasisCore basispanel 1.16.16, generated and checked
  by `client_page_setup.py`; settings rules from the verified runtime pitfalls.
- Specs for all 21 client commands (`references/commands/*.json`), from the Client-v2 docs.
- Runtime test runner (headless Chrome, profiles `production` and `local`) and one case per
  command. Local profile: 21/21 pass; known defects recorded for `view` and `schemalist`.
