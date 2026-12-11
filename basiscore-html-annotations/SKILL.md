---
name: basiscore-html-annotations
description: Convert static website front ends into BasisCore, for two independent targets. Server - analyze and annotate pages, request only project-specific IDs, and generate BasisCore Server BC and INC files. Client - browser-rendered pages with basis run=atclient commands, client Calls for shared parts, the AlaSQL and BasisCore 2.39.7 libraries and the client settings at the end of the page. Preserve original CSS and JavaScript.
---
# BasisCore HTML Annotations

This skill has two separate parts that share only this file. Commands with the same name
(print, view, list, tree, repeater, dbsource, ...) have different syntax on server and client:
never use one part's specs, scripts, examples or tests for the other.

## Step 0: choose the target (mandatory)

| The user wants | Target | Read first |
|---|---|---|
| `.bc` / `.inc` files, server rendering, DBSource, CALL/INC includes | **Server** (default) | `AGENTS.md`, then the server section below |
| browser rendering, `run="atclient"`, client settings (`host`), `$bc`, live/AJAX data | **Client** | `client/CLIENT.md` only |

If the request does not say, ask once which target is wanted. Do not mix targets in one output
unless the user explicitly asks for a hybrid page.

## Client target

Read `client/CLIENT.md`; it overrides everything else for client work. Use only files under
`client/` and `python client/scripts/run_client.py setup | check | test`. Every client page ends,
right before `</body>`, with the page setup block: AlaSQL, then
`https://basispanel.ir/asset/js/basiscore.2.39.7.js`, then `var host = {...}` (connection
`https://basispanel.ir/apicms`, `{##…##}` tokens via `default.binding.regex`). Every `<basis>`
must carry `run="atclient"`. Always ask the user for the dmnid, the site URL and project-specific
ids, and get a real API response before writing field names. To convert a static front end,
follow `client/references/CONVERSION.md` and `client/references/BASISPANEL_DATA.md`.

The older client files inside the server part (`scripts/convert_client.py`,
`references/CLIENT_CONVERSION.md`, `references/CLIENT_COMMAND_COOKBOOK.md`,
`generated/client-widgets.template.html`, `generated/hybrid-page.template.html`, and the `client`
sections of `references/commands/*.json`) are legacy and frozen. Never use them for client work.

## Server target (v0.3.0-dev.36)

### Mandatory current workflow

**dev.36 URL policy (read first):** Read `references/PROJECT_WORKFLOW_dev36.md`. All internal server-output URLs must begin with `/`, including static/dynamic links, assets, and generated INC files. Preserve full URL fields, social links, canonical, CDN bindings, protocol URLs, query-only pagination, and anchors. Engine normalizes and verifies; preview and external CSS/JS are unchanged.

**dev.35 native server modules:** Read `references/PROJECT_WORKFLOW_dev35.md`. Inventory, annotate and generate native `paging` and `comments` when present in design. Comments are `mode:comment`, never Schema; deliver actual `captcha.bc`, `add-comment.bc` and one shared `js/basis-comments.js`. Use native paging bound to the existing list member; preserve actual design and routes. (Client work now lives in `client/`; see the client section above.)

**dev.34 JSON-LD overlay:** Read `references/PROJECT_WORKFLOW_dev34.md` next. Every Single page requires semantic `seo.role` (home/about/contact/other). About and Contact use CMS ownerid; Show uses query.id; no manual JSON-LD IDs. The engine generates and verifies the required source and head script.

**dev.33 SEO overlay:** Read `references/PROJECT_WORKFLOW_dev33.md` before the inherited dev.32 contract. Open Graph is mandatory for Single/List/Show; use the exact owner `hosting/taglist` source and head renderer. The executable CLI automatically generates and validates them.

**ENTRY GATE:** Read `AGENTS.md` and `references/PROJECT_WORKFLOW_dev32.md` first. Use `scripts/run_project.py` for every new project; the underlying `project_workflow.py` engine is retained for archived plans, not the current entry point. Read `references/FORM_CONTRACT_dev32.md` for forms. You MUST run the executable workflow and deliver the actual BC/INC files, reports and delivery manifest. A CALL without a real separate target file is a failure. Never claim execution without tool results. The reviewed plan and answers are the agent-independent contract.

Read `references/PROJECT_WORKFLOW_dev31.md` next, then `references/PROJECT_WORKFLOW_dev30.md` for unchanged rules. dev.35 supersedes conflicting earlier instructions, including dev.32 and dev.31. The plan extension key remains `dev32` for compatibility. The skill itself is the BasisCore specialist. The user supplies the static front end and project-specific IDs, not a Schema dump, debugger, or runtime field map. Read `references/schema-knowledge.json` and `references/data-source-registry.json` as internal references. Do not require them from the user. Do not claim that static validation equals BasisCore compilation.

1. Inventory all pages together with `python scripts/project_scan.py FRONT inventory.json`. Inspect actual markup, CSS and JS read-only; understand all sections and repeated UI. The inventory is a proposal aid, not a complete semantic analysis.
2. Ask once whether fixed section headings should become dynamic (default no). Keep generic headings literal, unmarked, and without a data source unless explicitly approved; distinguish actual object/category titles and editorial content. Author an internal selector plan, using the owner's decisions in `references/PROJECT_WORKFLOW_dev30.md`. The AI authors this plan; never ask the user to author CSS selectors or determine standard commands, TypeIDs, PrpIDs, BLGIDs or ordinary filters. Decide data granularity and distinguish source type from renderer. Use real prototypes, full data-dependent layout; leave static markup unmarked. Extract shared CALLs only after checking ALL pages: at least two distinct pages must contain equivalent markup/function. Single-page components stay inline. Review variants before merging. All header UI (header, desktop/mobile menu, submenu, cursor and search overlay) belongs directly to ONE header.inc CALL when shared across at least two pages, without nested CALLs or separate menu/search/cursor INC files. Adjacent sibling ranges use endSelector; detached position-independent static header UI uses headerParts (keep original preview placement, assemble during conversion). Never move main content or scripts that depend on its position. For any uncovered area, continue analysis or report it; do not misclassify unknown sections as static.
3. Apply dev.31 CALL ownership and responsive member rules from `references/PROJECT_WORKFLOW_dev31.md`: contiguous dependent siblings extend the CALL end; separated dependencies carry explicit owner/append metadata. Compare complete source contracts in the same scope; use one member for identical data, and `-vmobile` for distinct reviewed mobile sources (including fallback sources). Apply dev.29 policies plus dev.30 design-aware additions: review all contact and text/date candidates including header/footer; use direct textIndex bindings for mixed content; confirm ambiguous service/project MID and use contentIntro semantic alias; compress only equivalent repeated Face prototypes; review fixed component relocation into header/footer; use breadcrumbs macro and shared root key per family. Use the dev.30 reviewed macros before annotation: main/hover image pairs, row-dependent attributes, full search result layout and all-member empty Group (create message if missing), featured/rest shared List, breadcrumb repair only if existing site convention, independent article sidebar fallback, current article media player, and paired text/largetext records. Audit intentional HTML additions; never add breadcrumb to a site without it. Set requireCoverageReview true for new projects. Review semantic-coverage.json and reanalyze unresolved candidates before conversion. Run `python scripts/run_project.py analyze FRONT plan.json REVIEW`. Deliver annotated HTML, manifests, review report, and **one** `project-requirements.json` with null ID slots. Preserve original preview markup except explicitly reviewed missing breadcrumb/search message additions in a staged copy; source files stay byte-identical. This stage never emits runtime files. Collect only project-specific IDs/ambiguous MID, form schema/runtime evidence when needed, SEO request evidence, and optional asset/link mappings. No synthetic project IDs.
4. After user supplies that completed file, run `python scripts/run_project.py convert REVIEW answers.json OUTPUT`. Missing or invalid IDs block conversion. Use internal field schemas and produce grouped DBSource declarations before DOCTYPE or at start of INC, one data member for identical data, unique member names. Preserve `@link`, exact social labels and existing UI/asset paths unless supplied replacements. Report any unsupported structure and resolve it explicitly rather than fabricate syntax.
5. Verify every INC is used by at least two distinct pages. Validate full region coverage, row templates, source binding, empty-data behavior, ID synchronization, no duplicated source/data, and asset preservation. Run `python -m unittest discover -s tests -v`. Never edit external CSS or JS. If an equivalent optimized class structure can be delivered, create a second variant with inline-only changes and explain differences; do not normalize layout differences. Static checks are not runtime certification.

### Scope and limits of this revision

Server flow is the default for this task; legacy client support is retained separately. Forms and core SEO wiring are supported by the dev.32 plan extension. Native Paging UI and native Comments are supported by the dev.35 overlay; separate Twitter Cards remain deferred. Unknown routing/layout variants or authenticated comments require verified evidence. Shared script runtime and actual CSS require confirmed project evidence. Run `python scripts/run_project.py verify OUTPUT` before delivery. Explicit selector plans are required for new executable workflow: autonomous semantic selector inference is not complete. Full-site output depends on a complete plan and project-specific IDs. Complex cross-container or interleaved layouts, near-identical include variants, and unsupported markup need AI-assisted review. Exact common component candidates are detected; variants are not automatically merged. Keep source files unchanged. Read `references/PROJECT_WORKFLOW_dev31.md` and `references/PROJECT_WORKFLOW_dev30.md` for the full decision policy and remaining boundaries. Legacy command docs and tests remain available, but legacy instructions cannot override the owner's current dev.36 policy.
