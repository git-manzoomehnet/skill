# Mandatory agent entry point — BasisCore Client (client-v0.2.0-dev.1)

Read this file for any client-side BasisCore work. It overrides every other instruction for the
client target. Use only files under `client/`. Never read, import or copy the server part
(`scripts/`, `references/`, `AGENTS.md` at the project root) for client work: commands with the
same name (print, view, list, tree, repeater, dbsource, …) have different syntax there.

## Hard rules

1. Every client page ends with the page setup block, right before `</body>`: AlaSQL, then
   BasisCore (`basiscore.2.39.7.js`), then the client settings `var host = {...}`. Generate it with
   `run_client.py setup`; read `references/PAGE_SETUP.md`.
2. Every `<basis>` command carries `run="atclient"`.
3. Write commands only as their spec in `references/commands/<core>.json` allows, and follow
   `references/BINDING.md`. In basispanel projects tokens are `{##source.member.column|(default)##}`
   (host `default.binding.regex`), never `[##…##]`.
4. Read `references/PITFALLS.md` before writing a command. Every face, layout and else-layout
   body goes inside `<script type="text/template">`.
5. Never invent ids. Always ask for the **dmnid**, the **site URL** and every project-specific id
   (category, article, relation `blgid`), and get a real API response before writing field names
   (they are case-sensitive). The connection `https://basispanel.ir/apicms` and the ids in
   `references/BASISPANEL_DATA.md` are fixed: never ask for them.
6. To convert a static front end, follow `references/CONVERSION.md` (one flat output folder,
   client Calls for shared parts, `text/bc-after-call` scripts, manifests, page by page).
7. A page is not delivered until `run_client.py check` passes and it was opened in Chrome with a
   mocked API (filled and empty). A command is not "working" until its runtime case passes.

## Layout

```
client/
  CLIENT.md                     this file
  references/
    PAGE_SETUP.md               libraries + client settings + activation (end of body)
    CONVERSION.md               static site -> client pages: workflow and owner rules
    BASISPANEL_DATA.md          apicms conventions: mid, typeid, view columns, cat, related, seo
    BINDING.md                  tokens, faces, code blocks (from the Client-v2 skill)
    DOM_ATTRIBUTES.md           data-bc-* markers and host keys (from the Client-v2 skill)
    PITFALLS.md                 verified traps, incl. our runtime findings
    TESTING.md                  how the static and runtime tests work
    command-registry.json       the 21 client commands
    commands/<core>.json        one spec per command: attributes, children, caveats, example, test
  assets/page-setup/
    libraries.json              library URLs per profile (production / local)
    host.settings.template.json client settings template (basispanel defaults)
  assets/includes/
    after-call-runner.html      end of scripts.html: runs text/bc-after-call scripts after Calls
    reveal.html                 standalone reveal script (pair with the .rv CSS rule)
    bc-helpers.html             bcSafeHtml, bcSizedImages (print OnProcessing)
    active-menu.html            end of header.html: active menu item
  templates/page.client.template.html
  scripts/
    client_page_setup.py        insert / check the page setup block, validate settings
    run_client.py               CLI: setup | check | test
  tests/
    test_page_setup.py          static tests
    runtime/                    browser runner, harness and one case per command
  generated/                    test reports
```

## Commands

```sh
python client/scripts/run_client.py setup page.html host.json out.html
python client/scripts/run_client.py check out.html [more.html ...]
python client/scripts/run_client.py test --profile production   # every command in Chrome
python -m unittest discover -s client/tests -v
```

## Status of this revision

- Page setup: libraries then host at the end of `<body>`, RegExp binding in host; implemented and
  tested (static tests + all 21 runtime cases with the `local` profile, npm basiscore 2.39.6).
  The `production` profile (basiscore 2.39.7) has to be run on a machine that can reach
  basispanel.ir and cdn.basiscore.net.
- Conversion of a static front end: documented workflow and rules (`CONVERSION.md`,
  `BASISPANEL_DATA.md`) with reusable include snippets; pages are converted by the agent page by
  page and checked with `run_client.py check` and a Chrome run. No automatic converter yet.
