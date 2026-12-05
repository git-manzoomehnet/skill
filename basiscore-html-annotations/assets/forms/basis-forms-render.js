(() => {
  'use strict';

  /* ================= 1) Schemas ================= */
  const SCHEMAS = [];            // [{ id, byWord: { wordId: {title, caption, required, viewType} } }]
  window.__ctSchemas = SCHEMAS;  // for console debugging

  // finds any object with schemaId + questions anywhere in the JSON (sources / data / ...)
  function collect(json) {
    try {
      const found = [];
      const walk = node => {
        if (!node || typeof node !== 'object') return;
        if (Array.isArray(node.questions) && node.schemaId) { found.push(node); return; }
        (Array.isArray(node) ? node : Object.values(node)).forEach(walk);
      };
      walk(json);

      found.forEach(s => {
        const byWord = {};
        s.questions.forEach(q => {
          const p = q.parts?.[0] || {};
          byWord[q.wordId] = {
            title: (q.title || '').trim(),
            caption: p.caption || '',
            required: !!p.validations?.required,
            viewType: p.viewType || ''
          };
        });
        const entry = { id: String(s.schemaId), byWord };
        const i = SCHEMAS.findIndex(x => x.id === entry.id);
        i < 0 ? SCHEMAS.push(entry) : (SCHEMAS[i] = entry);
      });
    } catch (e) {
      console.warn('[ct] collect failed', e);
    }
  }

  /* ================= 2) Fetch JSON from schemaUrl ================= */
  const loading = new WeakMap();       // form -> Promise
  const urlCache = new WeakMap();  // form -> schemaUrl (saved before the basis tag is removed)

  function rememberUrl(form) {
    if (urlCache.has(form)) return;
    const tag = form.querySelector('basis[core="schema"]');
    const url = form.dataset.ctSchema || (tag && tag.getAttribute('schemaUrl'));
    if (url) urlCache.set(form, url);
  }

  function loadSchemaFor(form) {
    rememberUrl(form);
    if (loading.has(form)) return loading.get(form);
    const url = urlCache.get(form);
    const p = url
      ? fetch(encodeURI(decodeURI(url)))
          .then(r => {
            if (!r.ok) throw new Error('HTTP ' + r.status);
            return r.json();
          })
          .then(json => {
            collect(json);
            const ids = String(url).match(/[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}/gi);
            if (ids) form.dataset.schemaId = ids[ids.length - 1];
          })
          .catch(err => console.warn('[ct] schema load failed:', url, err))
      : Promise.resolve();
    loading.set(form, p);
    return p;
  }

  const preload = () => document.querySelectorAll('form.order-form[data-ct-schema]').forEach(f => {
    if (f.dataset.ctSchema || f.querySelector('basis[core="schema"]')) loadSchemaFor(f);
  });

  /* ================= 3) Helpers ================= */
  const STAR_SVG =
    '<svg viewBox="0 0 20 20" fill="none" stroke="#ff7a00" stroke-width="1.4" stroke-linejoin="round">' +
    '<path d="M10 2l2.5 5 5.5.8-4 3.9.9 5.5-4.9-2.6-4.9 2.6.9-5.5-4-3.9 5.5-.8z"/></svg>';

  const isPlaceholderOpt = t => /^\s*لطفا/.test(t || '');
  const RE_EMAIL = /ایمیل|email/i;
  const RE_PHONE = /شماره تماس|تلفن|موبایل|همراه|mobile|phone/i;
  const RE_SHORT = /کد ملی|تاریخ|کد پستی|سن\b/;   // short fields in the 6-column grid

  function optionText(input) {
    const box = input.closest('label, [data-sys-text]');
    const t = input.getAttribute('aria-label') || box?.textContent || input.nextSibling?.textContent || input.value;
    return (t || '').trim();
  }

  function pickSchema(form, wordIds) {
    const sid = (form.dataset.schemaId || '').toLowerCase();
    if (sid) {
      const s = SCHEMAS.find(x => x.id.toLowerCase() === sid);
      if (s) return s;
      return null;
    }
    // fallback: schema with the most common wordIds
    let best = null, bestScore = 0;
    SCHEMAS.forEach(s => {
      const keys = Object.keys(s.byWord);
      const hit = wordIds.filter(w => s.byWord[w]).length;
      if (!hit) return;
      const score = hit * 1000 - Math.abs(keys.length - hit) - Math.abs(wordIds.length - hit);
      if (score > bestScore) { best = s; bestScore = score; }
    });
    return best;
  }

  function buildStars(title, opts) {
    const wrap = document.createElement('div');
    wrap.className = 'ct-stars';
    const p = document.createElement('p');
    p.textContent = title;
    const group = document.createElement('div');
    group.setAttribute('role', 'radiogroup');
    group.setAttribute('aria-label', title);

    const paint = n => btns.forEach((b, i) => b.classList.toggle('is-on', i < n));
    const btns = opts.map((r, i) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.dataset.s = i + 1;
      b.setAttribute('aria-label', i + 1);
      b.innerHTML = STAR_SVG;
      b.addEventListener('click', () => { r.click(); paint(i + 1); }); // real value is stored in BasisCore's hidden input
      group.appendChild(b);
      return b;
    });
    paint(opts.findIndex(r => r.checked) + 1);
    wrap.append(p, group);
    return wrap;
  }

  /* ================= 4) Build each question ================= */
  function processQuestion(q, ctx) {
    const ans = q.querySelector('[data-bc-answer-container]');
    if (!ans) return;

    const wordId = ans.dataset.bcSchemaInfoWord;
    const meta = ctx.schema?.byWord[wordId] || {};
    const titleEl = q.querySelector('[data-bc-question-title]');
    const title = (meta.title || titleEl?.textContent || '').trim();

    const radios = [...ans.querySelectorAll('input[type="radio"], input[type="checkbox"]')];
    const select = ans.querySelector('select');
    const input = ans.querySelector(
      'textarea, input:not([type="hidden"]):not([type="radio"]):not([type="checkbox"])'
    );
    const opts = radios.filter(r => !isPlaceholderOpt(optionText(r)));

    let kind = 'field';
    if (radios.length) {
      kind = !ctx.picks && opts.length >= 2 && opts.every(r => r.type === 'radio' && /^\d+$/.test(optionText(r))) ? 'stars' : 'rate';
    } else if (select) kind = 'select';

    // required: from JSON first, then DOM guess; "(اختیاری)" in the title always wins
    const required = !/اختیاری/.test(title) &&
      (ctx.schema ? !!meta.required : !!q.querySelector('[data-bc-required]'));

    q.style.display = 'contents';

    if (kind === 'stars') {
      ctx.extras.push(buildStars(title, opts));
      q.style.display = 'none';
      return;
    }

    const isRate = kind === 'rate';
    const isTextarea = input?.tagName === 'TEXTAREA' || meta.viewType === 'textarea';
    const field = document.createElement(isRate ? 'fieldset' : 'div');
    field.className = 'ct-f field' + (isRate ? (ctx.picks ? ' picks' : ' ct-rate') : '');
    if (ctx.cols === '2' && (ctx.halfWords.size ? !ctx.halfWords.has(String(wordId)) : ctx.index >= ctx.halfCount)) field.classList.add('ct-f--wide');

    if (ctx.cols === '6') {
      const short = ctx.short.has(String(wordId)) || RE_SHORT.test(title) || /calendar|date/i.test(meta.viewType);
      field.classList.add(isTextarea ? 'sp6' : short ? 'sp1' : 'sp3');
    }
    if (isTextarea) field.classList.add('ct-f--wide');

    // title + required star
    const head = document.createElement(isRate ? 'legend' : 'label');
    head.append(document.createTextNode(title));
    if (required) {
      const star = document.createElement('i');
      star.className = 'ct-req';
      star.textContent = '*';
      head.append(' ', star);
    }

    if (isRate) {
      const val = [...ans.querySelectorAll('ul[data-bc-validation-part]')];
      const labels = radios.map(r => {
        const t = optionText(r);
        if (isPlaceholderOpt(t)) return null;
        const l = document.createElement('label');
        if (ctx.picks) l.className = 'pick';
        const s = document.createElement('span');
        s.textContent = t;
        l.append(r, s);
        return l;
      }).filter(Boolean);
      const hidden = [...ans.querySelectorAll('input[type="hidden"]')];
      ans.replaceChildren(...labels, ...hidden, ...val);
      if (ctx.picks) {
        ans.classList.add('picks__row');
        ans.style.display = 'flex';
      } else ans.style.display = 'contents';

      // Preserve the schema selection semantics: never force checkbox exclusivity.
    } else if (select) {
      select.id = select.id || `ct-${ctx.id}-${wordId}`;
      head.htmlFor = select.id;
      if (required) select.setAttribute('aria-required', 'true');
      if (!select.parentElement.classList.contains('ct-sel')) {
        const w = document.createElement('span');
        w.className = 'ct-sel select';
        select.before(w);
        w.append(select);
        w.insertAdjacentHTML('beforeend', '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9.5l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>');
      }
    } else if (input) {
      input.id = input.id || `ct-${ctx.id}-${wordId}`;
      head.htmlFor = input.id;
      if (!input.placeholder && meta.caption) input.placeholder = meta.caption;
      if (required) input.setAttribute('aria-required', 'true');

      if (input.tagName === 'INPUT') {
        if (RE_EMAIL.test(title) && RE_PHONE.test(title)) {
          // Combined phone OR email must accept either value.
          input.type = 'text'; input.dir = 'auto'; input.removeAttribute('inputmode'); input.removeAttribute('autocomplete');
        } else if (RE_EMAIL.test(title)) { input.type = 'email'; input.dir = 'ltr'; input.inputMode = 'email'; input.autocomplete = 'email'; }
        else if (RE_PHONE.test(title)) { input.type = 'tel'; input.dir = 'ltr'; input.inputMode = 'tel'; input.autocomplete = 'tel'; }
        else if (/وزن|weight/i.test(title) && input.type === 'text') input.inputMode = 'decimal';
        else if (/نام شخص|نام و نام خانوادگی|نام شرکت/.test(title) && input.type === 'text') input.autocomplete = 'name';
      }
    }
    // special components (calendar, ...): the whole ans goes into the field untouched

    field.append(head, ans);
    q.querySelectorAll(':scope > ul[data-bc-validation-part]').forEach(u => field.append(u));
    q.append(field);
  }

  /* ================= 5) Render each form ================= */
  function renderForm(form) {
    if (form.dataset.rendered === 'true') return;
    const container = form.querySelector('[data-bc-schema-main-container]');
    const qs = container ? [...container.querySelectorAll('[data-bc-question]')] : [];
    if (!qs.length) return;

    // make sure the schema JSON has arrived first
    if (!form.dataset.schemaReady) {
      if (form.dataset.rendering) return;
      form.dataset.rendering = '1';
      loadSchemaFor(form).then(() => {
        form.dataset.schemaReady = '1';
        delete form.dataset.rendering;
        renderForm(form);
      });
      return;
    }

    const wordIds = qs
      .map(q => q.querySelector('[data-bc-answer-container]')?.dataset.bcSchemaInfoWord)
      .filter(Boolean);

    const ctx = {
      form,
      id: form.dataset.ctId || [...document.forms].indexOf(form) + 1,
      schema: pickSchema(form, wordIds),
      cols: form.dataset.ctCols || '2',
      halfCount: form.dataset.ctHalfCount === undefined ? Infinity : Number(form.dataset.ctHalfCount),
      halfWords: new Set((form.dataset.ctHalfWords || '').split(',').map(s => s.trim()).filter(Boolean)),
      index: 0,
      short: new Set((form.dataset.ctShort || '').split(',').map(s => s.trim()).filter(Boolean)),
      picks: form.dataset.ctPicks === 'true',
      extras: []
    };

    const grid = qs[0].parentElement;
    grid.classList.add('ct-grid', `ct-grid--${ctx.cols}`);
    qs.forEach((q, index) => { ctx.index = index; processQuestion(q, ctx); });
    const groups = (form.dataset.ctGroups || '').split(',').filter(Boolean).map(Number);
    if (groups.length) {
      const valid = groups.every(n => Number.isInteger(n) && n > 0) &&
        groups.reduce((a, b) => a + b, 0) === qs.length && qs.every(q => q.parentElement === grid) &&
        qs.every((q, i) => i === 0 || qs[i - 1].nextElementSibling === q);
      if (valid) {
        let offset = 0;
        groups.forEach(n => {
          const box = document.createElement('div');
          box.className = 'form-group';
          grid.insertBefore(box, qs[offset]);
          qs.slice(offset, offset + n).forEach(q => box.append(q));
          offset += n;
        });
      } else console.warn('[ct] schema count/order must match original form groups', form.id);
    }
    if (ctx.extras.length) grid.after(...ctx.extras);
    form.dataset.rendered = 'true';
  }

  function renderAll() {
    document.querySelectorAll('form.order-form[data-ct-schema]').forEach(f => {
      if (f.querySelector('[data-bc-schema-main-container]')) renderForm(f);
    });
  }

  /* ================= 6) Auto start ================= */
  let timer;
  new MutationObserver(() => {
    preload();                       // grab the URL before the basis tag is removed
    clearTimeout(timer);
    timer = setTimeout(renderAll, 80);
  }).observe(document.documentElement, { childList: true, subtree: true });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', preload);
  } else {
    preload();
  }

  // compatible with onRendered="renderFn1/2/3/..." without touching the HTML
  window.ctRender = renderAll;
  for (let i = 1; i <= 30; i++) window['renderFn' + i] = renderAll;
})();
