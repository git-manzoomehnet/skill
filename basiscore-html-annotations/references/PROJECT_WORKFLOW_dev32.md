# Owner-approved workflow — v0.3.0-dev.32

This is the inherited portable execution contract. Read dev.35, dev.34 and dev.33 overlays first, then this document, dev.31 and dev.30, and the internal registries. Previous rules apply unless overridden here. Do not copy old generated samples as if they were the current contract. No external service or proprietary agent is required for static generation. The agent analyzes design; Python generates the final artifacts. Identical reviewed plan + answers + engine version yields the same code. Different semantic judgments on new designs can still produce different plans; the review gates and golden fixture reduce, not eliminate, that difference.

## Required workflow and deliverables

1. Run `python scripts/project_scan.py FRONT inventory.json` on the **whole** project. Inspect original HTML, design, CSS and JS, including hidden mobile UI and forms. Never edit original files. Stage only approved changes. Review every shared component; use dev.31 ownership and source deduplication rules. Exact shared site header/footer cannot be omitted from the CALL plan without a recorded reason. Similar variants require explicit equivalence evidence. CALL means a real separate `.inc` file, not just a tag/comment. At least two distinct root pages must reach each INC. Header/footer ownership and dependency relocation are inherited. A one-page-only section stays inline.
2. Agent authors a complete semantic `plan.json`, using the previous version's `pages`, `sources`, and `regions` structures, plus the dev.32 extension below. Do not ask the user to author selectors. Read `references/FORM_CONTRACT_dev32.md`. Classify every original form (including shared occurrences) as schema, native comment, or intentionally static with reason. Classify every page as single/list/show. Record actual LID, current vs unrelated object, layout, and routing evidence. Keep static decisions literal. Do not invent IDs, request names or URL parameters. Report unresolved evidence instead of guessing.
3. Run `python scripts/run_project.py analyze FRONT plan.json REVIEW`. Deliver the actual annotated HTML, manifests, `project-plan.json`, `project-requirements.json`, `semantic-coverage.json`, `dev32-review.json` and analysis report. Do not generate BC/INC at this gate. Review unresolved coverage, then reanalyze. The user supplies only project data and any unresolved decision, not standard field IDs. Keep requirements in one file. If known confirmed Schema URL exists, prefill it with evidence.
4. Run `python scripts/run_project.py convert REVIEW answers.json OUTPUT`. Do not hand-write replacement output instead of running this command. No invented answer values. The code-only output contains all BC and INC files, `conversion-report.json`, and `delivery-manifest.json` (SHA-256 inventory). Include every generated file in the delivered ZIP; for a full project, also package the original unchanged assets and clearly label whether the package is code-only or full. Never imply external assets are included in a code-only ZIP.
5. Run `python scripts/run_project.py verify OUTPUT` and `python -m unittest discover -s tests -v`. Inspect generated BC, INC, and reports. Missing files, invalid IDs, unreviewed coverage, unresolved CALL targets, cycles, duplicate/one-page INCs, incorrect form ownership, and invalid XML form templates are blockers. Delivery must include real files, not pseudocode or a prose summary. When execution is unavailable, state that conversion is unverified and provide the plan or exact commands; never claim it ran. Verify again after any changes (regenerate through the plan). Static checks do not certify the server, actual Schema JSON, form API, browser rendering, or SEO indexing.

## Page SEO (owner examples)

**Single:** `cms.seo.title` and `cms.seo.description`, no extra producer for these. **List:** `request="seo"` DBSource with `member type="list" request="cat" id="[##cms.query.catid##]"`; a genuinely fixed category may use the approved category ID. **Show:** always current object `id="[##cms.query.id##]"`, never a fixed manual ID for the current object. The known example is `request="product"`; other values need actual evidence, not inference from MID. `preview="true"` is opt-in only where confirmed. Title and description follow `cms.seo.title|bcseo.page.title` and `cms.seo.description|bcseo.page.description`; the description fallback follows the owner's prior working example. The local name `bcseo` is reserved for the deterministic generator. Existing conflicting producers require reviewed migration; do not generate duplicate SEO sources.

Every page has exactly one canonical:

```html
<link rel="canonical" href="https:[##cms.request.full-url##]" />
```

Do not use rawurl, hardcoded domains, or multiple canonicals. For Show, JSON-LD is enabled by default via `name="bcjson" source="basiscore" lid="..." usedforid="[##cms.query.id##]"`, member `request="json-ld" type="scalar" name="json"`, and `[##bcjson.json.Column1##]` in `<script type="application/ld+json">`. Existing JSON-LD requires explicit review (`replaceJsonLd:true`) before replacement. The dev.34 overlay supersedes earlier optional JSON-LD flags: About/Contact and Show require JSON-LD; Single roles are mandatory. Open Graph is now implemented by the mandatory dev.33 overlay: read `PROJECT_WORKFLOW_dev33.md`. Separate Twitter Cards, further technical SEO, and additional Show request values remain pending owner examples; do not invent them. Preserve existing unrelated metadata and report it for later review.

## CALL and asset extraction

Header/footer calls (including named variants e.g. header-m.inc) receive `pageindex="[##cms.cms.pageindex##]"`. If LID != 1, **every** CALL in the page and its reachable includes must carry that LID. Mixed-language nested includes require reviewed separate variants. LID1 does not need an explicit attribute. Keep original common CSS/JS contents untouched. Identical external stylesheet links in head and external script load tags in head/body common to all pages are extracted as `style.inc` and `script.inc`, respectively, if in the same order and contiguous (whitespace allowed). Keep page-specific links/scripts, inline scripts/styles, preload, and their positions intact. Do not reorder interleaved loads to force an include; record a specific exception after dependency review. Byte-identical tags are required by the automated extractor; review formatting-only variants in plan rather than silently normalizing. Do not emit unused or singleton INCs. If a separate existing include is already planned, resolve ownership without duplicates. Verify actual CALL graph and all target files, not just the tag count.

## Pagination and native comments

The owner-provided native `request="paging"` and separate comment endpoints are now implemented by the mandatory dev.35 overlay. Read `PROJECT_WORKFLOW_dev35.md`; its plan, annotation, routing and form-mode rules override earlier deferred instructions.

## Plan extension (example, synthetic)

```json
{
  "dev32": {
    "forms": {},
    "assetExceptions": {},
    "includeExceptions": {}
  },
  "pages": {
    "index.html": {"regions": [], "seo": {"kind": "single", "role": "home", "lid": 1}, "forms": []},
    "products.html": {"regions": [], "seo": {"kind": "list", "lid": 1}, "forms": []},
    "product.html": {"regions": [], "seo": {"kind": "show", "lid": 1, "request": "product", "jsonLd": true}, "forms": []}
  },
  "sources": {}
}
```

For fixed list SEO use `categoryKey` or known `categoryId`; never both. For other Show requests provide `requestEvidence`. Add each original form occurrence in `pages[page].forms` (`selector`, `mode`, `key` or static `reason`), and each shared definition once in `dev32.forms` with owner scope and post-CALL selector. See form contract for runtime evidence and layout. The strict CLI sets `requireCoverageReview=true`. Older CLI remains for archived regression plans only; it is not the dev.32 entry point. The generated plan and answers are the portable project contract; share them with a second agent to reproduce the same decisions, not only raw HTML. Runtime tests and independent semantic interpretation by other models are not guaranteed.
