/* BasisCore client runtime test harness. Loaded before the page setup block.
 * A case defines `window.bcCheck = async (t) => { ... }` in its check.js.
 * The runner reads window.__bcResult when it is set. */
(function (g) {
  "use strict";
  const errors = [];
  g.addEventListener("error", (e) => errors.push("error: " + (e.message || (e.target && (e.target.src || e.target.href)) || "resource failed")), true);
  g.addEventListener("unhandledrejection", (e) => errors.push("unhandledrejection: " + (e.reason && e.reason.message || e.reason)));
  const origError = console.error.bind(console);
  console.error = function () {
    errors.push("console.error: " + Array.prototype.map.call(arguments, (a) => (a && a.message) || String(a)).join(" "));
    origError.apply(null, arguments);
  };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const norm = (s) => String(s == null ? "" : s).replace(/\s+/g, " ").trim();
  const show = (v) => { try { return JSON.stringify(v); } catch (_) { return String(v); } };

  function makeT(res) {
    const t = {
      $: (s, root) => (root || document).querySelector(s),
      $$: (s, root) => Array.from((root || document).querySelectorAll(s)),
      text: (s) => norm(typeof s === "string" ? (document.querySelector(s) || {}).textContent : s && s.textContent),
      texts: (s) => t.$$(s).map((e) => norm(e.textContent)),
      sleep,
      ok(v, msg) { res.assertions++; if (!v) res.failures.push(msg || "expected truthy"); return !!v; },
      eq(a, b, msg) {
        res.assertions++;
        if (show(a) !== show(b)) { res.failures.push((msg || "values differ") + ": expected " + show(b) + ", got " + show(a)); return false; }
        return true;
      },
      /* A behaviour documented as broken in some runtime version: never fails the case, but is reported. */
      known(v, msg) { res.known.push({ message: msg, holds: !!v }); return !!v; },
      async waitFor(fn, opts) {
        const timeout = (opts && opts.timeout) || 6000;
        const start = Date.now();
        let last;
        while (Date.now() - start < timeout) {
          try { last = await fn(); if (last && (!Array.isArray(last) || last.length)) return last; } catch (_) {}
          await sleep(40);
        }
        res.failures.push("timeout: " + ((opts && opts.message) || fn.toString().slice(0, 120)));
        return last;
      },
      fire(target, type, init) {
        const el = typeof target === "string" ? document.querySelector(target) : target;
        el.dispatchEvent(new Event(type, Object.assign({ bubbles: true, cancelable: true }, init)));
      },
    };
    return t;
  }

  async function run() {
    const res = { assertions: 0, failures: [], known: [], errors, runtime: {} };
    try {
      res.runtime.bc = typeof g.$bc !== "undefined";
      res.runtime.alasql = typeof g.alasql !== "undefined";
      res.runtime.host = typeof g.host !== "undefined";
      if (!res.runtime.bc) throw new Error("$bc is not defined: the BasisCore library did not load");
      await sleep(150);
      if (typeof g.bcCheck !== "function") throw new Error("case has no bcCheck");
      await g.bcCheck(makeT(res));
    } catch (e) {
      res.failures.push("exception: " + (e && e.stack || e));
    }
    if (g.bcAllowErrors) res.errors = errors.filter((m) => !g.bcAllowErrors.some((r) => r.test(m)));
    res.ok = res.failures.length === 0 && res.errors.length === 0;
    g.__bcResult = res;
  }
  g.addEventListener("load", () => setTimeout(run, 0));
})(window);
