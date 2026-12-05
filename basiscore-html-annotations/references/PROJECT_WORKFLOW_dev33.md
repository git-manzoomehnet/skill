# Owner-approved SEO overlay — v0.3.0-dev.33

Read after dev.34 with `AGENTS.md`, then the mandatory `PROJECT_WORKFLOW_dev32.md`, dev.31 and dev.30. The `dev32` plan extension remains unchanged for backward compatibility. The strict CLI generates Open Graph automatically; no agent-specific handwritten variant and no new project requirement or ID is needed.

## Open Graph (all Single, List and Show pages, all languages)

Exact owner example, placed before the page DOCTYPE with other data sources:

```html
<basis core="dbsource" source="hosting" name="tag" urlid="[##cms.seo.urlid##]">
  <member type="list" name="list" request="taglist" preview=""></member>
</basis>
```

In the page `<head>`:

```html
<basis core="print" datamembername="tag.list">
  <face>
    <meta property="@key" content="@value" />
  </face>
</basis>
```

- The URL context supplies `cms.seo.urlid`, independent of catid, object ID and LID. Do not add a guessed `lid`, `mid`, filter or fallback to this source. Preserve `preview=""` exactly as supplied.
- Emit one page-local source and one head Print. Do not place either in body, header/footer INC, style.inc or script.inc. The same key/value renderer handles all tags returned by the host; do not invent `og:title`, `og:image`, `og:type` values or fake a nonempty result.
- Replace direct literal head metadata whose property/name starts with `og:` (case-insensitive). Preserve unrelated metadata, canonical, title, description, JSON-LD and existing Twitter tags. The owner example does not document a separate Twitter Card request; if hosting returns Twitter tags too, review live duplicates before deployment.
- Existing structurally identical producer/consumer can be migrated and deduplicated. Conflicting reserved `tag` / `tag.list`, nested OG or shared INC OG require explicit migration before delivery rather than silently deleting unknown logic.
- The generator and strict verify enforce the contract for every BC and reachable INC. Runtime results depend on the SEO URL's hosting configuration. Empty output, escaping of actual key/value data, and final rendered tags must be verified on BasisCore before deployment; static tests do not establish live behavior.

Inherited SEO rules remain unchanged: Single direct cms.seo title/description, List SEO cat, Show current query.id, JSON-LD per dev.34 (About/Contact ownerid, Show query.id), one `https:[##cms.request.full-url##]` canonical. Native paging was subsequently confirmed in dev.35; independent Twitter Cards remain pending.
