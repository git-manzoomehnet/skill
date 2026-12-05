# Mandatory agent entry point — BasisCore HTML Annotations dev.36

Read `references/PROJECT_WORKFLOW_dev36.md` first (mandatory root-relative internal URL policy; preserve full social URLs and query-only links). Then read `references/PROJECT_WORKFLOW_dev35.md` (native Server-Side Paging and Comments, separate from Schema; required annotations and actual endpoint files), then `references/PROJECT_WORKFLOW_dev34.md`, then `references/PROJECT_WORKFLOW_dev33.md`; these override older SEO instructions. Classify each Single page by semantic role; About/Contact use CMS ownerid and Show uses query.id for JSON-LD. Use the existing `dev32` plan key. Open Graph is generated and verified by the engine on every Single/List/Show page.

Applies to Claude, ChatGPT, Codex, Gemini, Cursor and any other coding agent using this directory. Read `SKILL.md` and `references/PROJECT_WORKFLOW_dev32.md` before work. These instructions override older examples. Do not improvise a separate converter. Use `scripts/run_project.py` with the reviewed plan; deliver files, not just descriptions. If you cannot execute, disclose that limitation and do not claim a conversion or test pass.

1. Scan and inspect ALL pages and shared components; produce plan and annotated review using the strict CLI.
2. Get missing project data from the single requirements file; no invented IDs. Read dev.31/dev.30 inherited rules.
3. Convert with strict CLI, which writes real `.bc` and `.inc` files. A CALL without its target file is a failed delivery. Deliver every generated file, including `captcha.bc`, `add-comment.bc` and `js/basis-comments.js` when comments are present, and manifest, as a ZIP or directory. Preserve unchanged assets, label code-only vs full project.
4. Run `verify` and all tests; compare golden fixture for a repeatability check. Never claim BasisCore runtime certification without real runtime test.
5. Share the same plan and answers with any subsequent agent; semantic analysis of unreviewed designs is not mathematically deterministic.

Commands and full contract: `references/PROJECT_WORKFLOW_dev32.md`. No old workflow, no unnecessary static markers, no guessing, no hidden modifications to CSS/JS.
