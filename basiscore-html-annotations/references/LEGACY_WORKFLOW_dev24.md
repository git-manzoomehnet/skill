---
name: basiscore-html-annotations
description: Annotate, review and convert visually complete static HTML mockups into BasisCore Client or BasisCore Server implementation plans using paired BC:START/BC:END comments and a machine-readable manifest. Use when a designer or project manager chooses client/server execution for each HTML region, maps source fields, marks filtered faces among preview mocks, plans dbsource/api/print/list/view/tree/chart/call/group/repeater/schema/form/input/select/callback commands, validates delivery, or generates explicit handoff code without guessing backend contracts.
---

# BasisCore HTML Annotation Workflow — draft v0.3.0-dev.24

`BC:*` are **design-time annotations invented by this workflow**, never BasisCore runtime instructions. Do not claim these annotations are officially supported by the BasisCore Compiler. Client reference: BasisCore Client 2.39.6 docs supplied by user. Server reference: sanitized candidate samples v0.1.5 (1,918 candidate examples; zero compiler-approved examples). Distinguish documentary evidence from production validation.

## Annotation-only nested include task (mandatory when requested)
Read `references/NESTED_INCLUDES.md` first. Identify full shared header/footer and other approved include candidates as call regions; recursively inspect their contents, including mobile navigation, confirmed dynamic submenu levels, contact, social links and footer menus; apply `references/HEADER_POLICY.md` (logo, language and top-level menu static). Do not stop at call. Record immediate parent and planned fragment in manifest; use the new nested schema and example. Keep all original HTML and preview values; do not extract INC files or generate runtime code in annotation-only mode. Deliver annotated preview, manifest, coverage audit and static validation report; list missing/ambiguous content and source contracts. Do not mark nonexistent elements or invent runtime fields. The old converter still rejects nested regions; use convert_pages.py for explicit conversion.

## Required workflow

1. Read `references/ANNOTATION_STANDARD.md`, `references/EXECUTION_MATRIX.md` and the sidecar `assets/bc.manifest.v0.2.0.json`. For Persian designers read `references/DESIGNER_GUIDE.fa.md`.
2. Take a self-standing HTML/CSS preview from the designer. Identify each independently dynamic region and name it with unique ID. **Require the project manager to declare `target="server"` or `target="client"`**, or record the unresolved decision and stop generation for that region. Never infer execution location merely from visual similarity.
3. Add `<!-- BC:START id="..." target="server|client" command="..." source="..." -->` and paired `<!-- BC:END id="..." -->`. Omit `source` for event/fragment/no-source regions. Mirror `target`, `command` and optional logical `source` in the manifest. Keep markup valid and browser-previewable.
4. For `print`/`list`, use one or multiple visible prototypes with approved filters; read `references/FACE_FILTER_POLICY.md` before annotation or conversion. For server `repeater`, use an inline body with scopeName and optional nested commands, not a face; client retains legacy prototype. For `view`, use level-specific prototypes (`face-level-1`, `face-level-2`) instead; `tree` uses one face with `data-bc-child-slot`. Never copy mock records into generated commands.
5. Use `data-bc-field` for text and `data-bc-attr-href/src/alt` for dynamic attributes. For chart, schema, forms, callback and other non-template commands, put rendering/behavior contract in manifest, keep a static fixture in HTML. Do not copy preview-only JavaScript into production.
6. Declare all data producers under `sources`: `target`, `core`, `output`, field schema, ownership, auth classification, and status. For server `dbsource` do not guess `mid`, `lid`, connection or member; for client `api`, do not invent URL, credentials or response envelope.
7. Validate: `python scripts/validate_annotations.py assets/showcase.preview.html --manifest assets/bc.manifest.v0.2.0.json`. If errors stop and report them. This is **annotation validation**, not real Browser/Server runtime compilation.
8. Consult `references/CONVERSION_RULES.md` and generated examples. Only use `run="atclient"` for client commands. For server-oriented commands, omit it and require an actual server runtime. A client-only package cannot prove server execution.
9. Produce (a) annotated preview, (b) manifest, (c) implementation blueprints split by server and client, (d) static validation result, (e) unmapped dependencies and integration checklist, (f) tests for 0/1/12/30 items, events, auth and responsive accessibility.

## Documentation / resources

- `references/ANNOTATION_STANDARD.md`: authoritative proposed syntax and data contract.
- `references/EXECUTION_MATRIX.md`: Client-vs-Server choices and evidence by command.
- `references/CONVERSION_RULES.md`: conservative code generation rules.
- `references/DESIGNER_GUIDE.fa.md`: compact step-by-step Persian instructions.
- `references/SOURCE_AUDIT.md`: evidence, archive inventory and caveats.
- `assets/showcase.preview.html`: responsive self-contained preview covering 16 regions (matching the 16 manifest regions).
- `assets/bc.manifest.v0.2.0.json`: source/region/target handoff, unresolved dependencies.
- `generated/server-page.template.html`, `generated/client-widgets.template.html`: **wiring blueprints**, not verified executable integrations.
- `scripts/validate_annotations.py`: structural validator; `tests/test_annotations.py`: test cases.

## Critical principles

- **Visual sample ≠ production data limit**. Twelve demo cards become one `face` and eleven removed `mock` records.
- **Target belongs to the region and source independently.** A server view cannot depend on a client-only source. Client use of server data requires a declared server-to-client bridge.
- **One responsibility per region.** Separate source producer, renderer and interaction with explicit dependencies. `group` is a command container, not SQL GROUP BY.
- **Security:** no server credentials or privileged write endpoint directly exposed to client. Require authorization, CSRF and server-side validation for writes.
- **Verification:** mark `status="unresolved"` until the real endpoint/schema/runtime behavior is supplied and tested. Do not turn candidate dataset rows into approved truth.

## Command nesting policy (dev.2)
Read `references/command-registry.json` (relative to skill root) as the authoritative editable registry. Only commands with `allowsChildren: true` may own immediate BC child regions; currently call, group and server repeater, per project owner. All others are leaves. Ordinary HTML nesting, view faces and tree child slots remain allowed. Target/source restrictions still apply independently (server group and repeater documented; client repeater nesting unverified). In annotation-only mode do not extract; for explicit conversion use INCLUDE_CONVERSION.md and convert_pages.py.

## Mandatory header policy (dev.3)
Read `references/HEADER_POLICY.md` before annotating any header. Ask which existing submenu branches are data-driven; keep unconfirmed branches static and record pending.


Mandatory footer policy: read `references/FOOTER_POLICY.md` (or `FOOTER_POLICY.md` within references). Separate contact regions, company introduction (About Us) as an independent PRINT region, social links dynamic, all other content static except confirmed existing category submenus. This overrides earlier broad footer guidance.

## Explicit conversion (dev.6)
Read `references/INCLUDE_CONVERSION.md`; use `scripts/convert_pages.py` for multi-page include extraction and supported descendant conversion. Unsupported commands must stop rather than disappear. Deliver generated pages, INC files and conversion report.

## Command registry V2
Read `references/COMMAND_REGISTRY_V2.md` and the per-command JSON before planning. This release adds documentary metadata only; engine migration is pending.

## Data source planning (dev.10)
Read `references/DATA_SOURCE_POLICY.md` and `references/data-source-registry.json`; use `scripts/plan_data_source.py` for provisional semantic source plans. No automatic runtime generation from unresolved plans.

## Data source planning (dev.12)
Read `references/DATA_SOURCE_POLICY.md` and `references/data-source-registry.json`; use `scripts/plan_data_source.py` for semantic MID/LID and directional BLGID planning. For related queries use the current page MID (origin_content), never the related content MID; select destination through BLGID. Do not generate unresolved producers.

## Source parameter semantics (dev.13)
Read `references/DATA_SOURCE_POLICY.md` and `references/data-source-registry.json`. Select media format by actual file role (image=4, video=3, PDF=pdf); catalog and datasheet need further discrimination if both exist. Never substitute numeric MID for sourcemid. Use navcatid for category-path breadcrumb and navigationcat for object-path breadcrumb. Blank fixed request in Academy is unresolved, not permission to omit it. Preserve documented field case. No runtime generation in this stage.

## Semantic detection (Task 09)
Before annotation, run `python scripts/detect_semantics.py page.html --lid fa` and review the proposals. Supply explicit `--page-content` and `--page-kind` when filename evidence is insufficient. Read `references/SEMANTIC_DETECTION.md`. Never treat proposals as approved annotations or runtime contracts.

## Smart annotation (dev.15)
Read `references/SMART_ANNOTATION.md`. Use `scripts/smart_annotate.py` for review-gated flat server list/media/related annotation only. Do not bypass explicit approval, field mapping or header/footer policies. Runtime generation remains disabled.

## Field mapping (dev.16)
Use `scripts/map_fields.py` after approved smart annotation. Read `references/FIELD_MAPPING.md`. Review proposals before applying; no automatic runtime generation. Conditional faces, tree and view remain manual.

## DBSource drafts
Use `scripts/generate_dbsource.py` only for reviewed source plans; see `references/DBSOURCE_GENERATION.md`. Never treat drafts as runtime-verified or insert them automatically.

## Strict server conversion (dev.18)
For explicit server conversion use `scripts/convert_server.py` and `references/SERVER_CONVERSION.md`. Legacy converters remain prototypes, not production server syntax. Never mark a source integrated merely to bypass validation.

## Project sample evidence
Read `references/PROJECT_SAMPLE_EVIDENCE.md` before source planning. `scripts/sample_evidence.py` extracts review-only candidate groups; never merge across unverified scopes.

## Advanced server hierarchy (dev.20)
Read `references/ADVANCED_SERVER_HIERARCHY.md` before explicit Tree/View conversion. Strict server conversion supports explicit direct prototypes only; no runtime approval implied.

## Restricted client conversion (dev.21)
For explicit client Print conversion use `scripts/convert_client.py` and read `references/CLIENT_CONVERSION.md`. Other client commands and bridges remain manual. No runtime approval is implied.

## Dependency audit
Before deployment review, run `scripts/audit_dependencies.py` and read `references/DEPENDENCY_MANAGEMENT.md`. Do not merge or reorder sources automatically.

## Static integration verification (dev.23)
Read `references/INTEGRATION_TEST.md`; run the complete test suite. Keep annotation-only and conversion workflows separate. Passing static tests does not authorize deployment.

## dev.24 — project/service and blog aliases
Project and service share MID=19 and the service BLGID matrix in both directions (user confirmed). Preserve project/service visual semantics and distinct categories; do not guess catid. Blog/news are article aliases (MID=1). Independent category/list queries use destination MID, while related queries use origin MID. Read `references/STA_PRACTICAL_REVIEW.md` for the real-page detection audit. No automatic runtime integration.
