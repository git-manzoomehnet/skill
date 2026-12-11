# basispanel data conventions (client dbsource)

All requests: `<basis core="dbsource" run="atclient" source="basiscore" name="…" lid="1" …>`
against `connection.web.basiscore` = `https://basispanel.ir/apicms` (POST, with `dmnid`).
Field names below are as seen in real responses; **always confirm the case against the user's
real JSON** before writing faces, and record it in the manifest.

## Fixed ids (never ask)

| what | value |
|---|---|
| `lid` Persian | `1` |
| `mid` article | `1` |
| `mid` service / project | `19` |
| `mid` product | `20` |
| typeid summary / intro of an article | `7244` (member `typeid="7244,7249"`, face `@type_7244@`) |
| typeid date in the article / news schema | `7249` (`@type_7249@`) |
| view TypeID title | `150` |
| view TypeID description (products and projects, always) | `144` |
| view TypeID ordinary property | `140` |
| view TypeID images | `159` original, `160..162` small |
| relation product → product | `blgid="18"` |
| relation product → service/project | `blgid="1527"` |

Ask for everything else (root category ids, article ids, other `blgid`s, dmnid, site URL).

## Lists and paging

```html
<basis core="dbsource" run="atclient" source="basiscore" name="db" lid="1" mid="20" catid="{##cms.query.catid|(ROOT)##}">
  <member name="products" type="list" perpage="9" pageno="{##cms.query.pageno|(1)##}" order="id {##cms.query.sort|(desc)##}" size="240x300"></member>
  <member name="products-paging" type="list" request="paging" perpage="9" pageno="{##cms.query.pageno|(1)##}" count="3" parentname="products"></member>
</basis>
```

- List fields: `id`, `title`, `image`, `link`; with `size="WxH"` a column `00WWWX00HHHprp`
  (e.g. `00240X00300prp`) that must be renamed by `bcSizedImages`; face `@size_00240X00300prp||image@`.
- Paging rows have `sta` (`pre`, `no`, `nex`) and `page`; faces in order `sta = 'pre'`,
  `sta = 'nex'`, current page `page = {##cms.query.pageno|(1)##}`, then `page > 0`.
- Sort only newest/oldest: `order="id {##cms.query.sort|(desc)##}"` with `?sort=desc|asc`.

## Categories

- Tree: `<member name="list" type="tree" request="cat" parentid="ROOT">`; fields `catid`,
  `countid`, `title`, `image`, `link`, `urldescription` (lower case). The parent row is in the
  result: leave it out of lists (`catid <> ROOT`), no «همه …» item.
- Category title, description and image come from the category itself: h1 `@title@`, text
  `@urldescription@`; product category image by pattern `SITE/images/product-cat-@catid@.jpg`;
  service images are the original `@image@`.
- Link with fallback when the category has no SEO URL: `@link||('products.html?catid='+catid)@`.
- Count: `@countid@`; total of all sub categories with `postsql`
  (`select sum(countid) as cnt from [catcount.list] where catid <> ROOT`; never alias `total`).
- Breadcrumb of a detail page: `type="tree" request="navigationcat"` with `usedforid` of the item.

## Detail view (product, project, article)

`<basis core="dbsource" … mid="20" usedforid="{##cms.query.id##}"><member name="view" type="view"></member></basis>`

Real columns of `db.view`: `valueID, mid, groupid, prpID, UsedForID, TypeID, multi, ord,
vocabulary, Question, Answer, number, float, text, largetext`.

- Title: face `filter="TypeID = 150"`, `@Answer@`. Description: `filter="TypeID = 144"`, may be
  several rows, contains raw HTML (needs `bcSafeHtml`).
- A multi-value property is several rows with the same `prpID`. Group them for boxes and spec
  tables (inlinesource, no extra request):

  ```sql
  SELECT TOP 4 prpID, FIRST(Question) AS Question, REPLACE(GROUP_CONCAT(Answer), ',', '، ') AS Answer, MIN(ord) AS ord
  FROM [db.view] WHERE TypeID NOT IN (144,150,159,160,161,162) GROUP BY prpID ORDER BY ord
  ```
- A fixed text section of a page (e.g. "four steps") can come from an article's view
  (`mid="1" usedforid=ARTICLE`), one row per step: `@Question@` / `@Answer@` by `ord`.
- SEO text of a list page from an article view: `mid="1" usedforid="{##cms.query.articleid##}"`
  with `if`, face on the row whose `largetext` is not null. The key is always `articleid`.

## Gallery, related items

- Gallery: `source="media"` (host needs `connection.web.media` = apicms),
  `sourcemid="20" usedforid=…`, member `type="list" format="4"`; fields `largeimg`, `smallimg`.
- Related: `mid=<item mid> usedforid=…`, member `type="list" blgid=… perpage=N pageno="1"`; each
  with an `else-layout` message. Product page: 4 products (`blgid 18`), 3 projects (`blgid 1527`);
  «همه محصولات» → `products.html`, «همه پروژه‌ها» → `projects.html`.

## SEO in head

- `dbsource name="seo" request="seo"` with `<member name="page" type="list" request="product" id="{##cms.query.id##}">`:
  `{##seo.page.title|(fallback)##}`, `description`, `image` in `<title>`, meta description, og tags,
  canonical `SITE/product.html?id={##cms.query.id##}`.
- JSON-LD: `<member name="json" type="scalar" request="json-ld">` →
  `<script type="application/ld+json">{##jsonld.json.column1|()##}</script>`.
- Client-rendered head tags are only seen by crawlers that run JS.
