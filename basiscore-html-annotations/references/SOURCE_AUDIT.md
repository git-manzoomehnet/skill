# Source audit — 2026-10-12

## Supplied archives scanned

1. `client-Docs.zip`: 62 entries including `00-INDEX.md`, all `02-*` core chapters, `03-binding-syntax.md`, `04-run-modes.md`, `05-bc-attributes.md`, source/host/runtime guides. Reference calls itself BasisCore Client 2.39.6. The raw client TypeScript repository was NOT bundled here; therefore this package is based on its supplied source-analyzed documentation, not direct re-compilation of the client source.
2. `basiscore-instruction-pairs-v0.1.5.zip`: candidate 1,379 train / 128 validation / 411 test; 0 approved; 1,154 quarantine according to quality report. Sampled server code has `dbsource`, `print`, `call`, `tree`, `view`, `list` and other page composition patterns; no verified runtime compiler in archive.
3. `BasisCore-Server-Page-Generator-v0.1.0.zip`: generator source and static validator. Its own KNOWN-LIMITATIONS notes no real Compiler and no Approved dataset. Its validator treats `runat="server"` as a server hint, a tool-specific form that should NOT be conflated with client's `run="atclient"`.
4. `skill.zip` old v0.1.0: print-only marker+one face+mock converter; preserved its core principle while broadening to explicit Client/Server targets and more commands.

## Confidence and gaps

- High: Browser `run="atclient"` recognition, `bc-triggers` input/select/form, field template `@field@`, `group`/`repeater` purpose are attested by supplied Client docs.
- Medium: Server render/source syntax attested by candidate source excerpts but not compiler certified.
- Unresolved: server API contracts, MID/LID/tenant source mapping, client host config and remote endpoint URLs, bridge/hydration semantics, `schemaUrl`, mutation privileges. Integration templates intentionally contain placeholders.
- Out of scope: automated compile to page_il; connecting to live SQL Server, PostgreSQL, production BasisCore server, or a real browser runtime in this package.

## Command nesting policy (dev.2)
Read `references/command-registry.json` (relative to skill root) as the authoritative editable registry. Only commands with `allowsChildren: true` may own immediate BC child regions; currently call, group and server repeater, per project owner. All others are leaves. Ordinary HTML nesting, view faces and tree child slots remain allowed. Target/source restrictions still apply independently (server group and repeater documented; client repeater nesting unverified). In annotation-only mode do not extract; for explicit conversion use INCLUDE_CONVERSION.md and convert_pages.py.
