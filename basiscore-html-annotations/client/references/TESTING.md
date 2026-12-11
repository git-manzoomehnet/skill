# Testing client commands

Two layers:

1. **Static** (no browser): `python -m unittest discover -s client/tests -v`
   Page setup insertion, order, settings rules, activation rule, one runtime case per command.
2. **Runtime** (headless Chrome): `python client/scripts/run_client.py test --profile <name>`
   Builds one page per command from `client/tests/runtime/cases/<case>/`, puts the real page-setup
   block in it, checks it statically, then opens it in Chrome and runs its assertions.

Requirements for the runtime layer: Python 3.9+, Node 18+, Google Chrome or Edge (or
`BC_TEST_BROWSER=/path/to/chrome`). The first run does `npm install` in `client/tests/runtime`.

## Profiles

| Profile | Libraries | Use |
|---|---|---|
| `production` | the two URLs of the real site (`libraries.json`) | the result that matters: run it on a machine with internet access |
| `local` | npm `alasql` + npm `basiscore@2.39.6`, served by the runner | offline runs and CI; same commands, older public build |

Report: `client/generated/runtime-report.<profile>.json`. Only cases: `--only print,view`.
Watch the browser: `--headed`.

## A case

```
client/tests/runtime/cases/<case>/
  case.json   {"command": "<core>", "title": "...", "host": { client settings JSON }}
  body.html   the markup exactly as the converter will emit it
  page.js     optional: global functions the page needs (callback methods, component classes)
  check.js    window.bcCheck = async (t) => { ... }
  mocks/      optional: files served at /mock/<case>/... for any HTTP method
              ("x" also serves "x.json"); the runner logs requests at /__log
```

`t` has `$`, `$$`, `text`, `texts`, `eq`, `ok`, `waitFor`, `fire`, `sleep` and `known`.
`t.known(condition, message)` records a behaviour that is documented as broken in some runtime
version; it never fails the case, and the report says whether it is still broken or fixed in the
library under test. A case fails on any failed assertion, uncaught error or `console.error`,
except messages matched by `window.bcAllowErrors`.
