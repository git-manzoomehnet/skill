# Conservative conversion rules v0.2.0

## Stage 1 — source graph

Build producer nodes first from manifest `sources`. Require source ownership: `server dbsource` or `client api` (or an explicitly tested alternative). Do not infer MID, entity tables, endpoints, credentials, output member or response shape from preview data. `source` in BC marker resolves to a logical manifest source, not automatically to BasisCore runtime datamembername.

## Stage 2 — render graph

- A `target=server` region becomes server-owned code **without `run="atclient"`**; a client region becomes runtime code with it. Never leave two copies of one region active in the delivered page.
- Convert print prototype field tokens to `@field@` inside `<face>`, and remove **all** mocks; layout wraps `@child`. Preserve CSS, aria and responsive classes.
- `list`: similar face mechanics but use `core="list"`. Pagination and page size must be configured against actual source, not number of mocks.
- `tree`: use `idcol`, `parentidcol`, `nullvalue`, `<face>@child</face>` from verified platform syntax, validate real flat source.
- `view`: map face-level-1/2 to level 1/2, use groupcol, verify data grouping; cannot treat view as arbitrary nested JSON renderer.
- `repeater`: name local scope and use `[##scope.current.field##]`, not `@field@`. Children may include reactive controls. Client only based on current evidence.
- `chart`: verified chartType, x, y, datamembername on client; static CSS preview not runtime chart.
- `call`: replace preview fragment with configured include; URL/file must be supplied, never fabricated.
- `group`: client subtree context; needs explicit nested or standalone client components at integration stage.
- `form` / `input` / `select`: HTML controls should add `bc-triggers` and proper `name`; use a trusted server endpoint for saving. Do not silently wire writes.
- `schema`: require schemaUrl, resultSourceId and actual validation/authorization.
- `api`: responses can be raw JSON or BasisCore envelope; verify normalized source ID before binding renderers. Require CORS/auth policy.

## Stage 3 — unresolved target and boundary checks

- Stop when `target` is missing; no silent `client`/`server` default.
- Stop for server-view -> client-source mismatch; client-view -> server-source requires an explicit bridge.
- Do not convert arbitrary backend components into client just because docs list them.
- Do not expose tokens, sessions, authorizations or database secrets in client JS.
- Mark any template with `__PLACEHOLDER__`, null contract or untested method as **non-deployable blueprint**. Run real browser integration and real server Compiler to certify.

## Stage 4 — QA

Validate original markup, inspect converted mock deletion; test 0/1/12/30 data; verify RTL, keyboard, focus, links, image loading, responsive CSS, empty/loading/errors, authorization, mutations and caching. Report static/visual/compiler states separately.


## Nested annotation development gate
The legacy single-region converter still rejects nested regions. For explicit conversion use convert_pages.py; see INCLUDE_CONVERSION.md.

## Command nesting policy (dev.2)
Read `references/command-registry.json` (relative to skill root) as the authoritative editable registry. Only commands with `allowsChildren: true` may own immediate BC child regions; currently call, group and server repeater, per project owner. All others are leaves. Ordinary HTML nesting, view faces and tree child slots remain allowed. Target/source restrictions still apply independently (server group and repeater documented; client repeater nesting unverified). In annotation-only mode do not extract; for explicit conversion use INCLUDE_CONVERSION.md and convert_pages.py.

For alternative face templates use FACE_FILTER_POLICY.md; preserve approved filters and convert all prototypes, including inside INC files.
