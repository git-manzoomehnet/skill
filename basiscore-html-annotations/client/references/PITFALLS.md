# Verified client pitfalls

From the BasisCore.Client-v2 skill (checked against the 2.39.6 source) plus what the runtime
cases in `client/tests/runtime/cases` showed. Re-check against the production library with
`run_client.py test --profile production`.

## Found by our runtime cases

- `callback` does **not** run for a source that already exists in `host.sources` at start-up;
  only for publications after that (`$bc.setSource`, `api`, `dbsource`, inputs). Case: `callback`.
- `view` renders level-1 faces (group headers) but not level-2 faces (rows) in 2.39.6. Case: `view`.
- `schemalist` throws `reading 'answers'` and renders nothing when the answer record lacks one of
  the schema's questions. Case: `schemalist`.
- `schemauploader` publishes `<name>.uploading` after posting the answer JSON, and
  `<name>.uploaded` only when the answer has files for `blob` parts. Case: `schemauploader`.
- `total` is an AlaSQL keyword: `SUM(x) AS total` fails to parse. Use another alias.
- `chart` bars are `<path class="bar">` elements, not `<rect>`.
- The schema upload UI loads its file icons from `basispanel.ir`.

## From the 2.39.6 source

- Merge types are numbers: `0` replace, `1` append. A string is silently ignored.
- `dbsource` maps results to `<member>` elements by position; `tableName` in the response is
  ignored; result count must equal member count. `api` publishes each `sources[i]` under its
  `options.tableName`, or the whole JSON under `name` (default `cms.api`).
- `host.sources` accepts an array of rows or `{ data, options }`, not `{ rows }`.
- `bc-triggers` takes DOM event names (`keyup change`, `submit`), never source ids.
- HTML lower-cases attribute names; use lower-case keys where the runtime reads the name.
- `events` selectors: `#id.click` works, `.btn.click` does not bind.
- `call` with a non-POST method sends only `fileNames` and `siteSize`.
- `callback` handlers are not awaited; handle async errors yourself.
- `<tr>`, `<td>`, `<option>` templates must be inside `<script type="text/template">`.
- Face `filter` is a raw AlaSQL WHERE over column names: `filter="instock = 1"`.
- `group options="…"` is passed to `eval`: reference a global object.
- `inlinesource` join members need `jointype` (no default).
- Bar charts categorise by `group`, so a bar chart needs `group` and `y`.
- In `{{ }}` blocks, dependencies are tracked only for single-quoted
  `$bc.waitToGetSourceAsync('a.b')`.
- A text token re-rendered to an empty value throws; give text tokens a fallback
  (`[##app.query.value|()##]`).
- A column name containing `-` is evaluated as a subtraction in tokens.

## Found while converting a real site (2.39.x)

- Faces, layouts and else-layouts are parsed as **XML**. Always wrap their content in
  `<script type="text/template">`; close void tags (`<img … />`), write `&` as `&amp;`, give every
  attribute a value (`data-req=""`). Otherwise the output is a `parsererror` box.
- Raw HTML from the API (an unclosed `<br>`, a bare `&`) breaks the same parse. Convert such
  values with `OnProcessing="bcSafeHtml"` (DOM + XMLSerializer).
- A column whose name starts with a digit (`00240X00300prp` from `size="240x300"`) makes the
  whole face fail with a `SyntaxError`; rename it in `OnProcessing` (`bcSizedImages`).
- Field names are case-sensitive everywhere (faces, `filter`, `postsql`, inlinesource SQL):
  `TypeID`, `Question`, `Answer` in `view`; lower-case `catid`, `title`, `urldescription` in `cat`.
- A token fallback containing `|` (`{##seo.page.title|(A | B)##}`) splits the token and stops the
  whole runtime with `reading 'toLowerCase'`.
- `else-layout` shows only for an empty source, not when no face matched.
- `rownumber` is assigned before `filter`; a filtered-out parent still takes number 1.
- A `<basis>` inside `<table>` or `<select>` is moved out by the HTML parser: put the
  table/select in the layout template.
- `RangeObject` removes the `<basis>` element at initialize: detect filled Calls by the BC
  comment pair, not by `basis[core=call]`.
- Client Calls fill after `load`, in parallel; scripts that need their content must wait
  (`text/bc-after-call` + runner).
- `.reveal{opacity:0}` content stays invisible when the reveal script runs before content is
  printed or does not run at all: hide only under `html.rv` and observe added nodes.
