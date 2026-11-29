# BasisCore HTML Annotation Standard — DRAFT v0.2.0

**Scope:** authoring contract for HTML designers, project managers, and AI converters. Not parser/compiler syntax, not a native BasisCore core. Backward compatible with v0.1's `BC:START`, `BC:END`, `data-bc-role`, `data-bc-field`; v0.2 makes explicit target ownership mandatory and extends the manifest to source producers and non-print regions.

## Required marker format

```html
<!-- BC:START id="catalog.grid" target="server" command="print" source="catalog.products" -->
<div class="grid" data-bc-region="catalog.grid">
  <article data-bc-role="face"><h3 data-bc-field="name">Preview A</h3></article>
  <article data-bc-role="mock"><h3>Preview B</h3></article>
</div>
<!-- BC:END id="catalog.grid" -->
```

1. Markers are case sensitive ASCII HTML comments; IDs match `[A-Za-z][A-Za-z0-9_.-]*`. IDs unique within HTML and exactly match manifest.
2. `target` REQUIRED (`server` or `client`), `command` REQUIRED (see matrix), `source` REQUIRED iff a data consuming region. `source` is a logical key in manifest `sources`; **not** necessarily a runtime `datamembername` until mapping is provided.
3. Each region has exactly one visible HTML root annotated with `data-bc-region="id"`. In v0.3.0-dev.2, properly nested regions are allowed at arbitrary depth only when every immediate parent permits children in `command-registry.json`; crossing regions are forbidden. Each nested START declares parent="immediate.region.id" and the manifest mirrors parent. Child roots must be inside the parent HTML root. Validate fields and face/mock counts in their nearest region only. Legacy v0.2.0 remains flat.
4. `print`/`list`: one or multiple filtered faces per FACE_FILTER_POLICY.md. Legacy single-face and repeater rules remain supported. Preview count is not backend page size.
5. `view`: use `data-bc-role="face-level-1"` and `face-level-2`; set manifest `groupcol` and ensure source fields. `tree`: use one `face` prototype with `data-bc-child-slot` nested and manifest `idcol`, `parentidcol`, `nullvalue`. Real nesting/closure must be tested on target runtime.
6. Other commands (`api`, `dbsource`, `chart`, `call`, `group`, `schema`, `form`, `input`, `select`, `callback`) may present a normal static placeholder or HTML controls; configuration belongs in manifest. A DOM element with `bc-triggers` is a client runtime construct, not the same as a designer `data-bc-*` signal. Avoid adding actual `bc-triggers` in static preview until client code generation.
7. Bind leaf text via `data-bc-field="field"`, link/image fields via `data-bc-attr-href="field"`, `data-bc-attr-src="field"`, `data-bc-attr-alt="field"`. Source fields must be declared in `sources.{source}.fields`; retain safe placeholder URLs in the preview. Never bind raw unsanitized markup. Distinguish intended element attributes from general data metadata.
8. Every source has independently declared `target`, `core`, `fields`, `output`, `status`, `security`, `contract`. Server/dbsource contracts require a real connection/source, member/MID where applicable and authorization. Client/api requires actual URL, method, response mapping and CORS/auth. Unknown properties remain null or `__PLACEHOLDER__` with `status="unresolved"`.
9. A server region consuming a client-only source is invalid. Client consuming a server-only source is invalid unless `handoffs.serverToClient` maps a **specific bridge**, serialized data shape, cache/auth policy and status. Hybrid behavior uses **separate regions**, each with explicit target, or an explicit two-stage design; `target="hybrid"` is invalid to prevent unreviewed execution placement.
10. Never put private tokens, passwords, session identifiers, production customer records, or privileged server calls inside preview HTML or client config.
11. Before a source can be marked `integrated`, test actual runtime with 0, 1, 12 and more records; empty/loading/error states, trigger behavior and browser accessibility. Real server code requires compiler and tenant connection tests.
12. Treat HTML comments and attributes as **instructions for a converter**, not metadata executed by the browser. The converter removes them in generated output, except the design preview remains unchanged.

## Command group intents

| Annotation command | Region role | Target selection notes |
|---|---|---|
| `print` / `list` | repeated cards or rows | Server for SEO/initial content; client for live reactive lists |
| `view` / `tree` | groups/hierarchy | Choose target based on rendering and data access; confirm runtime-specific template syntax |
| `chart` | dashboard chart placeholder | Client for interactive charts; server chart only after server capability verification |
| `api` / `dbsource` | mostly source producers (manifest) | `api` on client with policy; `dbsource` on server for protected/SEO data |
| `call` | page fragment / include | Client fragment loading vs server composition are different execution paths |
| `group` / `repeater` | reactive/local-context UI | Client implementation supported by inspected client docs; server equivalence NOT inferred |
| `callback` / `input` / `select` / `form` | client event handling | HTML triggers and callback belong to client; writes require trusted backend |
| `schema` | CMS schema-driven form | Client; no API schema URL invented |

## Example decisions for project managers

- Product catalog cards: `target="server"` + `print` + `catalog.products` (SEO and first-paint); server `dbsource` connection unresolved until integration.
- Live price banner: `target="client"` + `print` + `catalog.liveprice` loaded via whitelisted client `api` endpoint.
- Search input and sort selector: `target="client"` + `input` / `select`; changing controls **does not automatically refetch a server-rendered list**; declare navigation to server route or a client data bridge.
- Newsletter form: `target="client"` + `form` publication, but `POST` executes on trusted server service with validation. HTML preview must not assert submitted successfully.

## Status values

`annotated` = markup is mapped; `unresolved` = integration details missing; `integrated` = real contract and runtime checks passed. A static validator PASS only proves structural consistency.

## Command nesting policy (dev.2)
Read `references/command-registry.json` (relative to skill root) as the authoritative editable registry. Only commands with `allowsChildren: true` may own immediate BC child regions; currently call, group and server repeater, per project owner. All others are leaves. Ordinary HTML nesting, view faces and tree child slots remain allowed. Target/source restrictions still apply independently (server group and repeater documented; client repeater nesting unverified). In annotation-only mode do not extract; for explicit conversion use INCLUDE_CONVERSION.md and convert_pages.py.

## سیاست هدر dev.3
لوگو، زبان و آیتم‌های سطح اول منو ثابت‌اند. فقط زیرمنوهای موجود و تأییدشده توسط کاربر نشانه‌گذاری شوند؛ موارد نامشخص pending بمانند. مرجع: `references/HEADER_POLICY.md`.


Mandatory footer policy: read `references/FOOTER_POLICY.md` (or `FOOTER_POLICY.md` within references). Separate contact regions, company introduction (About Us) as an independent PRINT region, social links dynamic, all other content static except confirmed existing category submenus. This overrides earlier broad footer guidance.
