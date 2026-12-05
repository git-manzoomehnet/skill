# Native server Paging and Comments — v0.3.0-dev.35

This owner-approved overlay supersedes all earlier statements that paging controls are unknown, and all rules that classify forms only as Schema/static. Read with AGENTS.md, SKILL.md, dev34 JSON-LD, dev33 Open Graph, dev32 workflow/forms, and dev31/dev30. The current branch is **Server-Side**. Do not start the new Client-Side architecture or mix client commands into native server paging/comment DBSource. Existing Schema form runtime remains unchanged. The `dev32` plan key remains the compatibility entry point.

## Evidence and scope

- Owner's Jahantab category List sample: paging producer at lines 86–89; category route lookup 94–97; UI/control branches 175–253. Source `basiscore`, `member request="paging"`, `parentname`, `perpage`, `pageno`, `count`, fields `sta` and `page`, statuses `pre/no/nex`. Observed `count="3"`; do not assert undocumented count semantics or total-count fields.
- Owner's Pumpjet article Show sample: identity, `listcomment`, and captcha sources at 36–44; comment form, nested View, empty state, AJAX and refresh near end of page. Separate owner-supplied `captcha.bc` and `add-comment.bc` endpoint examples. These are owner-provided working patterns, not independently tested runtime contracts. No private full project source or production IDs are bundled in the public skill.
- `tests/fixtures/dev35/` is the synthetic portable golden example. It includes a real shared Schema form and native comments on the same Show, plus native paging on a List. `project_scan.py` exposes high-confidence `serverModuleCandidates`. Agents must inspect all actual designs (including visually obvious components with nonstandard names), not depend on selector keywords alone.

## 1. Paging — exact native request

Use the existing page-local List member, not a second copy of the object list. Example with semantic member names:

```html
<basis core="dbsource" source="basiscore" mid="19" lid="1" name="db" catid="[##cms.query.catid##]">
    <member name="projects" type="list" perpage="20" pageno="[##cms.query.pageno|(1)##]" />
    <member name="projects-paging" type="list" request="paging" perpage="20" pageno="[##cms.query.pageno|(1)##]" count="3" parentname="projects" />
</basis>
```

MID, LID, image sizing, typeids, sort/order, link, and category use the existing confirmed List source contract. Do not infer MID=19 or perpage=20 from the sample. Page size follows the existing design capacity rule (columns × up to 4, cap 20), or explicit design-based `pageSize` in the plan (1–100). The page selector default is exactly `[##cms.query.pageno|(1)##]`. Member `parentname` is the actual **unqualified member name**, in the same DBSource. Use matching `perpage` and `pageno` on both; count defaults to the sample value 3, or reviewed explicit positive count (1–20). Preserve the parent's existing producer attributes. Do not add a different count/total request.

### Rendering rules

Keep the original paging wrapper, placement, direction, icons, classes, sizes, separators, and current-page styling. Map actual design prototypes to `pre`, `active`, `number`, `nex`; `pre` and `nex` may be ellipsis/jump controls as in owner example, not necessarily adjacent pages. Generate their exact design if present; never invent navigation UI on pages without it. Preserve inner text slot wrappers, use `@page` for numeric controls, `aria-current="page"` for the active page. The active Face precedes the normal Face. Filters (server syntax):

```html
<face filter="sta='pre'">...</face>
<face filter="sta='no' and page &lt;&gt; 0 and page=[##cms.query.pageno|(1)##]">...</face>
<face filter="sta='no' and page &lt;&gt; 0 and page &lt;&gt; [##cms.query.pageno|(1)##]">...</face>
<face filter="sta='nex'">...</face>
```

Use separate Print blocks for previous, numeric, next to preserve owner order. No fake page numbers. Remove numeric mock IDs if they would repeat; reject other repeated IDs until reference review. `page=0` is never a numeric control. Hide whole paging wrapper for empty list, empty paging source and the observed `RowNumber='1'` single-page guard. This guard is adopted symmetrically for both routes; the owner sample applied it in the pretty-URL branch only. Verify the actual BasisCore meaning of RowNumber/one-page response on deployment; no invented total field or assertion of live correctness.

### Links / SEO

- `route:"query"`: `?catid=[##cms.query.catid##]&pageno=@page` (serialize `&amp;`).
- `route:"pretty"`: `?pageno=@page` on an existing optimized path, with `routeEvidence`.
- `route:"auto"` (default): one `basiscore` category lookup, same MID/LID, `request="cat"`, `parentid="[##cms.query.catid##]"`, postsql selecting link/catid for the current category. Branch by empty/nonempty category link; query vs pretty respectively. The two wrappers are mutually exclusive at runtime. Do not hardcode a domain, SEO slug, CATID or a page number. Do not inherit the example's `noindex,nofollow` or rel=nofollow as a universal SEO rule. The current canonical/Open Graph/JSON-LD rules remain.
- This executable adapter covers the supplied category-query List pattern and one paging control per page. For fixed-category, search, custom filter parameters, load-more/infinite scroll, JS filters, multiple independent pagers or responsive duplicates with different structures: explicitly flag for review and extend the adapter with a confirmed routing contract; do not silently drop query parameters or claim complete conversion. Do not use the legacy deferred instructions to omit a recognized pager.

### Plan (agent authored; user does not write selectors)

```json
{
  "paging": {
    "selector":"#pagination", "source":"projects", "items":"ul",
    "templates":{"pre":"li.prev","active":"li.active","number":"li.number","nex":"li.next"},
    "mocks":["li.mock"], "pageSize":20, "count":3, "route":"auto"
  }
}
```

`source` is the existing semantic source key (page-local List, `limit:"pagination"`, `categoryQuery:true`, actual desktop `columns`). `items` defaults to `:self`. Templates and mocks are distinct direct children of the selected items container; map every child. `numberText` optionally selects a leaf inside the number anchor to preserve icons or inner wrappers. If the design only has one numeric prototype, the agent should record actual active styles and adapt the reviewed prototype, not invent new styles; current adapter requires two prototypes in review. Unrecognized layouts require explicit review, not guessed generic CSS.

## 2. Comments — not Schema

When the actual design has a comments section (normally current Show), plan native `comments` and classify the form occurrence as `mode:"comment"`. Do not allocate a Schema GUID, form N, `homeFormN`, `demo.dataN`, `editobject`, Schema API, or Schema form scripts for comments. No new project ID is needed. Derive MID from current Show source's resolved contract (not always 1 or 20). Preserve query object identity `[##cms.query.id##]`. Do not automatically add comments to every Show without a designed section. A semantic comment candidate cannot be quietly marked static; an intentionally excluded candidate requires a documented `moduleExceptions` reason. Source-only/read-only comment layouts, user reply submission, authenticated identity, multiple comment widgets on the same page, and comments in a shared include need a separately verified adapter rather than fake functionality.

Page sources:

```html
<basis core="dbsource" source="userbehavior" name="bccomment" usedforid="[##cms.query.id##]">
    <member name="list" type="list" request="listcomment" />
</basis>
<basis core="dbsource" source="trust_login" name="bccommentcaptcha" cache="refresh">
    <member name="code" type="scalar" request="captcha" />
</basis>
```

Use `basis core="view" datamembername="bccomment.list"`, level 1 `@comment` and actual guest label (observed guest label, not a fabricated username), `@child` at the location of the designed reply prototype, level 2 `@username` and `@comment`, and an `else-layout` from the actual empty state. Do not guess root username/date/avatar field names or fabricate data. If design lacks reply prototype, no new reply UI is invented; explicit review required to display replies. `emptyLayout:true` supports a separate full empty wrapper sibling of the normal list; otherwise item and empty prototypes share the list container. Preserve headings, spacing, cards, and existing CSS. Reject repeating IDs; review placeholder authors/dates/avatars. Never duplicate example comment text.

### Form / endpoints

The owner example posts to `/add-comment.bc` and reloads `/captcha.bc?type=1`. Keep two actual files with these names, once per site, not CALLs, not normal content pages; no full HTML/head/SEO/CALL in endpoint fragments. No per-page captcha or comment endpoint variant. See `scripts/dev35_server.py` for executable templates. Wire fields:

| Field | Mapping |
|---|---|
| `usedforid` | current Show query id |
| `mmmm` | actual current Show MID; legacy wire spelling retained for compatibility |
| `title` | visible author input, required |
| `name` | hidden, mirror visible author on submit (generator design decision; owner sample hidden `db.name.answer` is not a confirmed List field) |
| `userid` | guest `0` in form; server endpoint also uses `0`, rather than trusting a mutable form identity |
| `comment` | actual textarea, required |
| `captcha` | typed security code, required |
| `captchaid` | dynamic token from same image response |

`add-comment.bc` retains `source="userbehavior"`, `request="comment"`, scalar `Column1` statuses `ok` and `not ok`, `comment="_comment"`, `<params><add name="comment" value="[##cms.form.comment##]" /></params>`, and `[##cms.query.parentid|(0)##]`. It retains the provided `trust_login` rkey lookup as reference; guest mode does not rely on its unconfirmed response field. The owner endpoint accepted form userid; generated guest-only endpoint intentionally enforces 0 on server. Authenticated mode requires verified rkey response and server-side authorization. Never trust a browser-supplied user ID. `usedforid`, `mid`, `parentid`, session, moderation, rate limiting, sanitization and permission validation must be verified server-side on deployment. The sample's optional email/phone field `data` is serialized but not persisted by the shown endpoint: preserve if designed, record `extraFieldsReview`, never claim storage until a confirmed backend mapping is supplied. No native file upload support in this learned contract.

`captcha.bc` returns fresh image + hidden token using the owner `trust_login/captcha` example; `cache="refresh"` comes from the owner's initial Show source and is also applied to the endpoint to request a fresh token. Initial form preserves the image's existing dimensions/class, with dynamic source. Refresh changes only image src and hidden value; no replacement of designed wrapper. Both endpoints return fragments. The add endpoint marks the actual status in `data-comment-status` so success is not guessed from HTTP 200 or message text. No fixed colors or new CSS; use existing `statusClasses` or the status data attribute. For non-Persian pages supply localized messages in the plan, while the shared endpoint retains its known Persian fallback.

One generated JS file `js/basis-comments.js` shared by all comment-bearing pages, linked once on each. It uses standard browser event handling and POST serialization, no extra library or Schema scripts. Require a reviewed legacy listener decision; do not duplicate existing submit, AJAX or refresh handlers. Old inline `onsubmit`/`onclick` must be explicitly migrated; leave unrelated JS untouched. Validate input, lock repeat submissions, handle network and unknown responses, preserve draft on failure, reset only on confirmed `ok`, refresh captcha after submission or refresh click, parse only expected server response status and captcha fields (do not inject arbitrary response HTML). Live moderation/published-list update is not assumed: successful submission does not automatically fabricate an approved visible comment. Browser mock tests cover client behavior only, not server permission checks or rendering.

### Plan

```json
{
  "forms":[{"selector":"#comment-form","mode":"comment"}],
  "comments":{
    "selector":"#comments","objectSource":"current-article","form":"form",
    "fields":{"author":"#author","comment":"#message","captcha":"#security-code","captchaId":"input[name=captchaid]","captchaImage":"img.code-image","refresh":"button.refresh","result":".comment-result"},
    "list":".comment-list","item":".comment-card","empty":".empty-comments","mocks":[".mock-comment"],
    "commentText":".message","authorText":":scope > b","guestLabel":"کاربر مهمان",
    "reply":".reply","replyText":".reply-message","replyAuthor":".reply-author",
    "identity":"guest","listenerReview":"Reviewed: no old AJAX listener", "prototypeReview":"No mock author/date/avatar fields remain"
  }
}
```

All selectors other than top-level module and form decision are relative to their documented container; see golden plan. `fields.result` must be a leaf/empty message slot, not the wrapper containing designed children. `statusClasses` optionally maps success/error to existing CSS classes. `messages` for non-Persian LID must contain success, invalid, network, captchaError, captchaMissing, captchaRefreshFailure. For `_textarea` typo correction provide `textareaSelectorReview` and ensure CSS/JS targets real textarea; if external CSS requires changes, review rather than silently breaking layout. For clean poor IDs, optional `idRenames` map with `renameReview`: engine updates local label/for, ARIA and anchor references, rejects known external CSS/JS or outside-HTML dependencies. It cannot prove dynamic/computed JS selectors or remote stylesheet references; agent must inspect them. Preserve classes that carry design/behavior. Do not rename wire names `mmmm`, `captchaid`, endpoint filenames or public API identifiers merely for aesthetics. Any incompatible custom layout is a blocker and needs reviewed extension, not generic replacement.

## 3. Mandatory annotations, reports and delivery

Use `project_scan.py`, then strict `run_project.py analyze` with the full existing semantic plan plus page `paging` and/or `comments`. Review detects high-confidence unhandled candidates, enforces module ownership and distinct form modes, writes `data-bc-module` markers, source/role/binding markers for controls, form fields, comment and reply prototypes, and `dev35-review.json` plus page manifests. The HTML preview design remains intact; these markers are removed before conversion. `project-requirements.json` has no new separate IDs for these modules. `moduleExceptions` maps precise candidate selector to an explicit reason when intentionally excluded.

Use `convert` to generate code, including real endpoint files and new shared JS asset for comments. Existing CSS/JS and Schema forms stay unchanged. `conversion-report.json.dev35` lists generated source identities, paging configuration, comments identity and mapping decisions, endpoint and asset inventory. `verify` checks endpoint content, exact parent-member link, matching pageno/perpage/count, active/normal/status filters, routes, comment source/current ID, form wire names, comment view/empty/reply, captcha, independent runtime script and digest manifest. Removing a generated endpoint or corrupting paging or comment wiring is a delivery failure even if manifest is rehashed. Endpoint fragments are intentionally excluded from normal page SEO checks. No comment module on a project without comments. No client module changes in this release.

Portable required commands remain `python scripts/run_project.py analyze FRONT PLAN REVIEW`, `convert REVIEW ANSWERS OUTPUT`, `verify OUTPUT`, and `python -m unittest discover -s tests -v`. Optional browser mock test `python tests/browser_comments_mock.py` requires Playwright/Chromium. Golden outputs for a fixed reviewed plan/answers are deterministic; independent semantic planning by different agents and live BasisCore behavior are not certified. Before production, test real first/middle/last/empty and one-page responses, pretty and query URLs, actual captcha caching, correct submission/invalid captcha, server identity and permission validation, moderation, markup escaping and real original design on desktop/mobile. Separate Twitter Cards, authenticated comments, additional comment response fields and unsupported paging variants require further verified examples.
