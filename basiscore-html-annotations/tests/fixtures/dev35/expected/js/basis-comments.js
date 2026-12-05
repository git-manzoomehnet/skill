/* One shared runtime for native comments; no Schema form hooks. */
(() => {
  'use strict';
  const busy = new WeakSet();
  const states = new WeakMap();
  const rootOf = node => node.closest('[data-comment-module]');
  const formOf = root => root.querySelector('form[data-comment-form]');
  const localized = (root,key,fallback) => root.getAttribute('data-comment-message-'+key) || fallback;
  function message(root, text, state) {
    const el = root.querySelector('[data-comment-result]');
    for (const k of ['success','error']) {
      const classes = (el.getAttribute('data-comment-'+k+'-class')||'').split(/\s+/).filter(Boolean);
      if (classes.length) el.classList[k===state?'add':'remove'](...classes);
    }
    el.textContent = text; el.dataset.commentStatus = state;
  }
  async function refresh(root) {
    const form = formOf(root), img = form.querySelector('[data-comment-captcha-image]'), token = form.elements.namedItem('captchaid');
    const version = (states.get(form) || 0) + 1; states.set(form, version);
    token.value = ''; form.elements.namedItem('captcha').value = '';
    const r = await fetch('/captcha.bc?type=1', {cache:'no-store', credentials:'same-origin'});
    if (!r.ok) throw new Error('captcha HTTP');
    const doc = new DOMParser().parseFromString(await r.text(), 'text/html');
    const image = doc.querySelector('img[src]'), id = doc.querySelector('input[name="captchaid"]');
    if (!image || !id || !id.value) throw new Error('captcha response');
    const url = new URL(image.getAttribute('src'), location.href);
    if (url.origin !== location.origin) throw new Error('captcha origin');
    if (states.get(form) !== version) return;
    img.src = url.href; token.value = id.value;
  }
  async function requestRefresh(root) {
    const f = formOf(root); if (busy.has(f)) return; busy.add(f);
    try { await refresh(root); } catch { message(root,localized(root,'captcha-error','دریافت کد امنیتی ناموفق بود. دوباره تلاش کنید.'),'error'); }
    finally { busy.delete(f); }
  }
  document.addEventListener('click', e => {
    const trigger = e.target.closest('[data-comment-refresh]'); if (!trigger) return;
    const root = rootOf(trigger); if (!root) return; e.preventDefault(); requestRefresh(root);
  });
  document.addEventListener('keydown', e => {
    const trigger = e.target.closest('[data-comment-refresh]:not(button)');
    if (trigger && (e.key==='Enter'||e.key===' ')) { e.preventDefault(); requestRefresh(rootOf(trigger)); }
  });
  document.addEventListener('submit', async e => {
    const form = e.target; if (!form.matches('form[data-comment-form]')) return;
    e.preventDefault(); if (busy.has(form)) return;
    const root = rootOf(form); if (!root) return;
    if (!form.checkValidity()) { form.reportValidity(); return; }
    if (!form.elements.namedItem('captchaid').value) { message(root,localized(root,'captcha-missing','ابتدا کد امنیتی را تازه‌سازی کنید.'),'error'); return; }
    busy.add(form); const buttons = [...form.querySelectorAll('button[type="submit"],button:not([type]),input[type="submit"]')];
    const prior = buttons.map(b=>b.disabled); buttons.forEach(b=>b.disabled=true);
    try {
      const data = new FormData(form); data.set('name', String(data.get('title')||''));
      const response = await fetch(form.action,{method:'POST',body:new URLSearchParams(data),credentials:'same-origin',cache:'no-store'});
      if (!response.ok) throw new Error('comment HTTP');
      const doc = new DOMParser().parseFromString(await response.text(),'text/html');
      const status = doc.querySelector('[data-comment-status]');
      if (!status || !['ok','not ok'].includes(status.dataset.commentStatus)) throw new Error('comment response');
      const ok=status.dataset.commentStatus==='ok';
      message(root,localized(root,ok?'success':'invalid',status.textContent),ok?'success':'error');
      if(status.dataset.commentStatus==='ok') form.reset();
    } catch { message(root,localized(root,'network','ثبت دیدگاه ناموفق بود. دوباره تلاش کنید.'),'error'); }
    finally {
      try { await refresh(root); } catch { const t=root.querySelector('[data-comment-result]');t.textContent+=' '+localized(root,'captcha-refresh-failure','دریافت مجدد کد امنیتی ناموفق بود.'); }
      buttons.forEach((b,i)=>b.disabled=prior[i]);busy.delete(form);
    }
  });
})();
