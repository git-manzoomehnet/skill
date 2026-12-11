# Converting a static front end into client pages

This is the workflow and the rules the owner set while converting a real site page by page.
Data conventions of the basispanel API (mid, typeid, view columns, related items, SEO) are in
`BASISPANEL_DATA.md`. Face traps are in `PITFALLS.md`.

## 0. Ask first (never guess)

Ask once, before writing any dbsource or host:

1. **dmnid** (`default.dmnid`, a string).
2. **Site URL** (e.g. `https://denasanatco.com/`). Every image `src` from the API starts with it.
3. **Project-specific IDs** the page needs: category ids (`catid`, `parentid`), sample ids for
   testing (`?id=`, `?catid=`), article ids used as content blocks, relation ids (`blgid`) that are
   not in `BASISPANEL_DATA.md`.
4. **A real API response** (Network tab JSON of the `apicms` request) for every new source, so field
   names are written with their exact case.

Fixed, never asked: the connection (`https://basispanel.ir/apicms`), the token format `{##…##}`,
the library URLs, and the fixed typeids in `BASISPANEL_DATA.md`.

Work page by page, starting with the easiest page. A page the user sends again replaces the
earlier source of that page.

## 1. Output layout

- One flat folder: pages and include files side by side. No `converted/`, `annotated/` or other
  sub folders. Only assets keep their folders: `css/`, `js/`, `images/`, `fonts/`.
- Client only, unless the user explicitly asks for server output.
- Next to each page: `PAGE.manifest.json` (sources, members, ids, regions, removed parts,
  static-for-now parts, open questions). Optional `PAGE.annotated.html` with the markers of step 3;
  removing all `data-bc-*` attributes and BC comments from it must give the original page back
  byte for byte (test it).

## 2. Shared parts become client Calls

- A part becomes a Call only when at least two pages contain it. Small differences such as
  `class="active"` are not a reason for a separate include.
- Include files are `.html`: `header.html`, `footer.html`, `mobile-app.html` (mobile tab bar and
  sheets), `scripts.html` (end of body: to-top button, reveal, shared script, after-call runner) and
  `styles.html` (in `<head>`, holds only `<link rel="stylesheet" href="css/style.css">`).
- Markup of a client Call, with its markers (the markers stay in the delivered page):

  ```html
  <!-- BC:START id="call.header" target="client" command="call" file="header.html" -->
  <basis core="call" run="atclient" file="header.html"></basis>
  <!-- BC:END id="call.header" -->
  ```

  Never `pageindex` on a client Call (server only). Never extra marker tags such as
  `<template data-bc-call>` (technical and SEO reasons).
- Head meta tags (charset, viewport, theme-color, manifest, icons, og, title) stay in the page:
  a client Call renders after `load`.
- Shared `<style>` becomes a real file `css/style.css`. Base64 fonts inside it become files
  `fonts/<Family>-<weight>-<subset>.woff2` referenced as `url(../fonts/…)`.
- Active menu state: remove `class="active"` / tab bar `class="on"` from the include and set it with
  a small script at the end of the include: current file name, then `body[data-parent]` (except the
  home page), then a `data-page` alias map for detail pages (e.g. `products` → `categories.html`).
  Template: `assets/includes/active-menu.html`.

## 3. Script order: `text/bc-after-call`

Client Calls fill after `window.load`, in parallel. Any page or shared script that needs Call
content or `$bc`:

- becomes `<script type="text/bc-after-call">` with its code unchanged;
- is run, in document order, by the runner at the end of `scripts.html`
  (`assets/includes/after-call-runner.html`). The runner finds each Call by its
  `BC:START … command="call"` / `BC:END` comment pair and waits until each pair contains an
  element other than `BASIS` (RangeObject removes the `<basis>` at initialize, so counting
  `basis[core=call]` does not work). Load listeners added late run at once. After at most 4 s it
  runs anyway, so a Call that never fills cannot hide the page.
- Scripts inside a Call file do run (the runtime builds it with `createContextualFragment`).
- Functions the runtime calls while rendering (`OnProcessing`, `OnRendered`) are plain
  `<script>` globals in the page: `assets/includes/bc-helpers.html` (`bcSafeHtml`,
  `bcSizedImages`).

Reveal animations must never depend on these scripts: hide `.reveal` only under `html.rv`
(`.rv .reveal{opacity:0…}`, `.rv .reveal.in{opacity:1…}`) and use the standalone script
`assets/includes/reveal.html` (adds `rv`, IntersectionObserver, MutationObserver for content
printed later). If it does not run, content stays visible.

## 4. Dynamic regions

- Find every data-dependent region; mark it like the server part but with `target="client"`:
  `<!-- BC:START id="page.region" target="client" command="print" source="db.list" -->` …
  `<!-- BC:END id="page.region" -->`.
- Producers (`dbsource`, `inlinesource`) go together after the header Call, in one
  `BC:START id="page.data" command="dbsource"` block.
- Replace demo data: remove the page's data arrays and the JS that rendered them; keep only UI
  behaviour (toggles, tabs, gallery clicks via event delegation on a fixed container).
- A container that was empty in HTML and filled by JS gets its face from that JS template.
- A part the user says should "stay static for now" keeps its original HTML; if JS built it,
  write the JS output as static HTML. Record it under `static_for_now`.
- A part the project has no data for is removed (not a placeholder). Record it under `removed`.
- SEO data (`request="seo"`) is used only in `<head>` (title, description, og, canonical), never
  in visible content.

## 5. Writing prints

- **Every** face, layout and else-layout body is inside `<script type="text/template">…</script>`,
  always, with void tags closed (`<img … />`), `&` written `&amp;`, and every attribute given a
  value (`data-req=""`).
- Field names exactly as in the API JSON (case-sensitive) in `@field@`, `filter`, `postsql` and
  inlinesource SQL.
- `@expr@` is JS without spaces: `@link||('products.html?catid='+catid)@`,
  `@String(rownumber).padStart(2,'0')@`.
- Image `src`: `SITE@image@` with `OnProcessing="bcSizedImages"` (strips the leading `/`; renames
  `00240X00300prp` to `size_00240X00300prp`).
- Values from the API that may hold HTML or `&`: `OnProcessing="bcSafeHtml"`.
- Several states in one print: filtered faces. `else-layout` shows only when the source is empty,
  not when no face matched; add a filtered default face for that.
- `rownumber` (from 1) is counted before `filter`: when the parent row must be left out and a
  running number is needed, derive a source first with inlinesource
  (`SELECT * FROM [cat.list] WHERE catid != ROOT`).
- `<table>`/`<select>` around a print: put the whole `<table>…@child…</table>` or
  `<select>…@child…</select>` in the layout template and `<tr>`/`<option>` in the face (a
  `<basis>` inside a table or select is moved out by the HTML parser).
- Optional query parameters: make the dbsource conditional,
  `if="'{##cms.query.catid|()##}'!=''"`.
- Members map to results by position: member count must equal result count.

## 6. Test before delivery

- `run_client.py check` on every page.
- Open each page in headless Chrome with the local library and a mocked `apicms` built from the
  real JSON (empty and filled cases): header/footer, active menu and tab bar, every region, empty
  messages, forms, reveal visibility, `script[type="text/bc-after-call"]` count 0, no console
  errors. Compare shared parts with the original page.
