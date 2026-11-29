# Expanded command cookbook (Client 2.39.6)

The examples below are based on the supplied `client-Docs.zip`. They are **runtime samples, not browser-executed tests**. Real `host`, sources, credentials, source IDs, endpoints and event lifecycle must be provided by the deployment. Do not embed these runtime commands directly in the annotated preview; the preview uses `BC` comments and static mock DOM.

## 1. `print` — reactive cards
```html
<basis core="print" run="atclient" datamembername="catalog.liveprice">
  <layout><div class="prices">@child</div></layout>
  <face><article>@name@ — @price_text@</article></face>
</basis>
```

## 2. `list` — rows / text list
```html
<basis core="list" run="atclient" datamembername="content.news">
  <face><li><a href="@link@">@title@</a></li></face>
</basis>
```

## 3. `view` — grouped FAQ / level faces
```html
<basis core="view" run="atclient" datamembername="faq.items" groupcol="questionId">
  <face level="1"><section><h3>@question@</h3>@child</section></face>
  <face level="2"><p>@answer@</p></face>
</basis>
```

## 4. `tree` — flat parent/child rows
```html
<basis core="tree" run="atclient" datamembername="catalog.categories"
  idcol="id" parentidcol="parent_id" nullvalue="null">
  <face><li>@title@<ul>@child</ul></li></face>
</basis>
```

## 5. `chart` — visualization; consumer only
```html
<basis core="chart" run="atclient" datamembername="analytics.monthly"
  chartType="bar" x="month" y="amount" chartTitle="فروش ماهانه"></basis>
```

## 6. `api` — browser transport
```html
<!-- Replace endpoint; clarify JSON envelope and required auth/CORS -->
<basis core="api" run="atclient" name="catalog.liveprice"
  url="__APPROVED_URL__" method="get"></basis>
```

## 7. `dbsource` — client transport via approved BasisCore connection
```html
<!-- Endpoint/source `bookapi` is a documentary example, not this project's real contract -->
<basis core="dbsource" source="__CONFIGURED_CONNECTION__" name="catalog" run="atclient">
  <member name="list" />
</basis>
```

## 8. `inlinesource` — local transform (not a shortcut for JSON fixture)
```html
<!-- Verified client docs show join and SQL-based member operations; do not assume arbitrary JSON members are supported in this version. -->
<!-- Prefer $bc.setSource("demo.products", rows) for a simple local mock source. -->
```

## 9. `call` — reusable HTML fragment
```html
<basis core="call" run="atclient" file="__APPROVED_FRAGMENT__.html"></basis>
```
Requires configured `connection.web.callcommand` and/or URL in host settings.

## 10. `group` — local client context
```html
<basis core="group" run="atclient">
  <basis core="print" run="atclient" datamembername="app.users">
    <face><p>@name@</p></face>
  </basis>
</basis>
```

## 11. `repeater` — per-record child context
```html
<basis core="repeater" run="atclient" name="rec" datamembername="recommendations.items">
  <p>[##rec.current.name##] — [##rec.current.reason##]</p>
</basis>
```

## 12. `callback` — source event / JS handler
```html
<basis core="callback" run="atclient" triggers="catalog.liveprice" method="handlePricesUpdated"></basis>
<script>
function handlePricesUpdated(arg) {
  if (!arg || !arg.source) return;
  // Non-privileged UI response. Review idempotency and handler lifecycle.
}
</script>
```

## 13–14. Native HTML `input` and `select` — client event publication
```html
<input name="ui.search" bc-triggers="keyup change" type="search" />
<select name="ui.sort" bc-triggers="change">
  <option value="recent">جدیدترین</option>
  <option value="name">نام</option>
</select>
```
Use native HTML with `bc-triggers`; do NOT generate `<basis core="input">` as the default pattern.

## 15. Native HTML `form` — client source publication (not server submit)
```html
<form name="ui.newsletter" bc-triggers="submit">
  <input name="email" type="email" required />
  <button type="submit">Submit</button>
</form>
```
Backend POST, authorization, anti-CSRF and validation remain a separate trusted workflow.

## 16. `schema` — schema-driven UI
```html
<button data-open-profile>Open</button>
<basis core="schema" run="atclient" schemaUrl="__APPROVED_SCHEMA_URL__"
  displayMode="new" button="[data-open-profile]" resultSourceId="profile.result" direction="rtl"></basis>
```
Do not claim a schema has been loaded without configuring `schemaUrl`.

## 17. `schemalist` / 18. `schemauploader`

Both are covered in `client-Docs/02-07-schemalist.md` and `02-08-schemauploader.md`, but they require schema and upload contracts. `schemauploader` mutates upload answers and may handle files; without endpoint and `usedforid`, stop and request integration values. Static previews may mark `command="schemalist"` or `schemauploader` and use a placeholder; do not invent working upload code.

## 19. `cookie`

Covered by `02-12-cookie.md` with `name`, `value`, `max-age`, `path`. Client JavaScript cookies cannot set `HttpOnly`; sensitive sessions remain server-owned.

## 20. `component.*`

Covered by `02-21-component.md`, dynamic registry/loader requires an approved repository and manager contract; treat as explicit project integration, not a simple HTML annotation rendering shortcut.

## 21. Generic HTML elements with `bc-triggers`

Covered by `02-20-unknown-html.md`, `05-bc-attributes.md`; `button`, `div` or `span` can publish events using `bc-name` / `bc-value` / `bc-triggers`, but triggering does not imply remote mutation by itself.

## Server-side boundary

The server Candidate dataset includes `dbsource`, `print`, `list`, `view`, `tree`, `call`. The generator provided with the project has **no compiler**. Never assume the other 2.39.6 browser commands also exist on the server. The `generated/server-page.template.html` is a compilation candidate with unresolved MID/connection, not a deployed output.

## Command nesting policy (dev.2)
Read `references/command-registry.json` (relative to skill root) as the authoritative editable registry. Only commands with `allowsChildren: true` may own immediate BC child regions; currently call, group and server repeater, per project owner. All others are leaves. Ordinary HTML nesting, view faces and tree child slots remain allowed. Target/source restrictions still apply independently (server group and repeater documented; client repeater nesting unverified). In annotation-only mode do not extract; for explicit conversion use INCLUDE_CONVERSION.md and convert_pages.py.
