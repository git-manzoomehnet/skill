# Page setup (mandatory for every client page)

Every client page ends with this block, **right before `</body>`**, in this order:

```html
  ...page content, client Calls, page scripts...
  <!-- bc-client:page-setup:start -->
  <script src="https://cdn.basiscore.net/_js/alasql.min.js"></script>
  <script src="https://basispanel.ir/asset/js/basiscore.2.39.7.js"></script>
  <script>
  var host = {
    "autoRender": true,
    "settings": {
      "connection.web.callcommand": { "url": "./", "verb": "GET" },
      "default.call.verb": "GET",
      "connection.web.basiscore": { "url": "https://basispanel.ir/apicms", "verb": "POST" },
      "default.dmnid": "4277",
      "default.binding.regex": /\{##([^#]*)##\}/
    }
  };
  </script>
  <!-- bc-client:page-setup:end -->
</body>
```

Never write this block by hand. Generate it:

```sh
python client/scripts/run_client.py setup page.html host.json out.html
python client/scripts/run_client.py check out.html
```

`setup` removes any existing block (also an old one in `<head>`), puts the new one before
`</body>`, validates the settings and runs `check`. The library URLs come only from
`client/assets/page-setup/libraries.json` (profile `production`); change a version there, never in
a page.

## Why this order works

- The library reads the global `host` lazily, on window `load` (or the first `$bc` call), and
  caches a copy. A `host` declared after the library script, but before `load`, is seen. Changing
  it after `load` has no effect. A `host` in `<script type="module">` is invisible.
- With `alasql` already global, the library does not load it from `host.dbLibPath`. Face `filter`,
  `postsql`, `inlinesource` SQL and AlaSQL helpers then work.
- Page scripts that use `$bc`, or that need content from client Calls, must not run before this
  block: write them as `<script type="text/bc-after-call">` (see `CONVERSION.md`).

## The settings (`host`)

Template: `client/assets/page-setup/host.settings.template.json`. In the JSON file a RegExp is
written as the string `"/pattern/flags"` under a key ending in `regex`; `setup` emits it as a real
JS RegExp literal and `check` reads it back.

Fixed for basispanel projects (never ask):

| key | value | why |
|---|---|---|
| `connection.web.basiscore` | `{"url":"https://basispanel.ir/apicms","verb":"POST"}` | every `dbsource source="basiscore"` |
| `connection.web.media` | same URL | only when a `dbsource source="media"` (gallery) is used |
| `connection.web.callcommand` | `{"url":"./","verb":"GET"}` | client Calls of include files next to the page |
| `default.call.verb` | `"GET"` | |
| `default.binding.regex` | `/\{##([^#]*)##\}/` | tokens are written `{##source.member.column\|(default)##}` |

Always ask the user: `default.dmnid` (string, e.g. `"4277"`). Never guess it or leave it empty.

`check` rejects:

| Rule | Reason |
|---|---|
| order other than AlaSQL, BasisCore, host; or block not last in `<body>` | the agreed page layout |
| unknown top-level key (`Settings`, `AutoRender`) | ignored by the runtime |
| a `*verb` value not upper case | a lower-case `get` is sent with a body and the browser rejects it |
| `connection.<provider>.<name>` with an unknown provider | the whole runtime stops with a `TypeError` |
| empty or placeholder `default.dmnid` | sent to the server as the text `null` |
| a `*regex` setting that is not `/pattern/flags` | it must be a RegExp |
| `[##…##]` tokens while `default.binding.regex` is set | they are not bound any more |
| client `call` with `pageindex`, or without `connection.web.callcommand` | server-only attribute / no connection |
| inline script using `$bc` before the library (except `text/bc-after-call`) | `$bc` is undefined |
| `sources` entry as `{ rows: [...] }`, `mergeType` not `0`/`1` | silently ignored |

## Activation

Every `<basis>` element needs `run="atclient"` (any case). Without it the browser leaves the
element alone: no error, no output. `input`, `select`, `form` and `unknown-html` are plain HTML
elements with `bc-triggers`, not `<basis>` tags.
