# Execution and command coverage — Client 2.39.6 / server candidates v0.1.5

| Core / mechanism | Client evidence | Server evidence | Practical markup / constraints |
|---|---|---|---|
| print | verified in supplied client docs | candidate instances | `run="atclient"` for browser; omit `run` for server; `<face>`, optional `<layout>` `@child` |
| list | client docs, examples | candidate instances | repeated rows; do NOT assume client/server pagination identical |
| view | client docs | candidate instances | multi-level faces and `@child`, groupcol from docs; test matching schema |
| tree | client docs | candidate instances | idcol, parentidcol and nullvalue; flat rows, not nested JSON |
| chart | client docs | **not found in server candidates** | prefer client; avoid generating unsupported server chart claims |
| api | client docs | **not found in server candidates** | browser GET/POST depends on configured server and response shape; no hidden secrets |
| dbsource | client docs | candidate instances | loader delegates to connection; server MID/source/member must be supplied |
| call | client docs | candidate instances | fragment load; server and client endpoints/config differ |
| group | client docs | not found in candidate code | client local context boundary, not aggregation |
| repeater | client docs | not found in candidate code | client scopes per row, `${name}.current` |
| callback | client docs | not found in candidate code | method JavaScript callback; make idempotent |
| input / select | client docs via HTML + bc-triggers | not server command equivalents | use DOM elements with `bc-triggers` and `name`, not custom editor `data-bc-*` |
| form | client docs via `<form bc-triggers="submit">` | not found in candidate code | frontend publishes source; backend handles writes securely |
| schema / schemalist / schemauploader | client docs | not found in candidate code | schemaUrl, displayMode, resultSourceId and validated backend |
| cookie | client docs | no server evidence in candidate | do not handle HttpOnly or server sessions via browser core |
| inlinesource | client docs (join/sql postprocess) | client docs, no candidate examples | prefer `$bc.setSource` for simple static fixtures; no source invented |
| HTML `bc-triggers`, bc-name | client docs | N/A | these are runtime attributes, separate from proposal `data-bc-field` |

## Run-mode trap

The inspected Client v2.39.6 implementation recognizes `<basis run="atclient">` as active browser components. Missing `run` means client runtime does not activate the command. On server, `run` omitted is only *intended* to be server-owned: live server compilation is separate and unverified here. `runat="server"` occurs in some server static validation flows; do not synthesize both conventions without knowing the deployment pipeline.

## Evidence/quality

Client evidence is the 62-file `client-Docs.zip`, generated against a shipped 2.39.6 client source according to its own index; the raw TypeScript bundle is not included in this upload. Server evidence is `basiscore-instruction-pairs-v0.1.5.zip` (1,379 train +128 validation +411 test candidate rows, ZERO approved). User-provided generator has no real compiler; it uses static checks. Treat server syntax as example-backed rather than formally certified.

## Command nesting policy (dev.2)
Read `references/command-registry.json` (relative to skill root) as the authoritative editable registry. Only commands with `allowsChildren: true` may own immediate BC child regions; currently call, group and server repeater, per project owner. All others are leaves. Ordinary HTML nesting, view faces and tree child slots remain allowed. Target/source restrictions still apply independently (server group and repeater documented; client repeater nesting unverified). In annotation-only mode do not extract; for explicit conversion use INCLUDE_CONVERSION.md and convert_pages.py.

## Command registry

| Command | Allows BC children (current default) |
|---|---|
| api | false |
| call | true |
| callback | false |
| chart | false |
| cookie | false |
| dbsource | false |
| form | false |
| group | true |
| inlinesource | false |
| input | false |
| list | false |
| print | false |
| repeater | true (server only) |
| schema | false |
| schemalist | false |
| schemauploader | false |
| select | false |
| tree | false |
| view | false |
