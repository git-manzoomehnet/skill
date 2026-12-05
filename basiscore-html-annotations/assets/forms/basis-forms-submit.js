(() => {
  'use strict';

  const MAX = 30;          // max number of forms
  const SHOW_MS = 2500;    // message display time (ms)
  const BUSY_MAX = 15000;  // release the button if no response arrives within this time

  const MSG = {
    ok: 'پیام شما با موفقیت ثبت گردید.',
    err: 'مشکلی پیش آمده، لطفا مجدد تلاش نمایید.',
    captchaWrong: 'لطفا کپچا را به درستی وارد کنید.',
    captchaEmpty: 'لطفا کد امنیتی را وارد کنید.'
  };
  // per-form override: data-ct-msg-ok / data-ct-msg-err / data-ct-msg-captcha-wrong / data-ct-msg-captcha-empty
  const msg = (form, k) => form.dataset['ctMsg' + k[0].toUpperCase() + k.slice(1)] || MSG[k];

  /* find form number n from its [data-btn-addN] button */
  const formOf = n =>
    document.querySelector(`[data-btn-add${n}]`)?.closest('form') ||
    document.querySelector(`form.homeForm${n}`);

  /* ---------- result message (created inside the form) ---------- */
  function toast(form, n, text, type) {
    let box = form.querySelector('.responsMsg');
    if (!box) {
      box = document.createElement('div');
      box.className = `responsMsg responsMsg${n}`;
      box.setAttribute('role', 'status');
      box.setAttribute('aria-live', 'polite');
      box.style.transform = 'scale(0)';
      box.innerHTML = '<div class="para"><span></span></div>';
      form.append(box);
    }
    const span = box.querySelector('span') || box.querySelector('.para');
    span.textContent = text;
    box.classList.remove('is-ok', 'is-error');
    box.classList.add(type === 'ok' ? 'is-ok' : 'is-error');
    box.hidden = false;
    box.style.display = '';
    box.style.transform = 'scale(1)';
    clearTimeout(box._t);
    clearTimeout(box._hideT);
    box._t = setTimeout(() => {
      box.style.transform = 'scale(0)';
      box._hideT = setTimeout(() => { box.hidden = true; }, 250);
    }, SHOW_MS);
  }

  /* ---------- button: prevent double submit ---------- */
  function setBusy(form, n, on) {
    const btn = form.querySelector(`[data-btn-add${n}]`);
    if (!btn) return;
    btn.disabled = on;
    form.dataset.ctBusy = on ? '1' : '0';
    form.setAttribute('aria-busy', String(on));
    clearTimeout(form._busyT);
    if (on) form._busyT = setTimeout(() => { setBusy(form, n, false); toast(form, n, msg(form, 'err'), 'error'); }, BUSY_MAX);
  }

  /* ---------- captcha ---------- */
  function refreshCaptcha(form) {
    const input = form.querySelector("input[name='captcha']");
    if (input) input.value = '';
    form.querySelector('.refressh')?.click();   // BasisCore's own refresh button
  }

  function resetForm(form) {
    form.reset();
    form.querySelectorAll('.ct-stars button.is-on').forEach(b => b.classList.remove('is-on'));
    refreshCaptcha(form);
  }

  /* ---------- onSourceN: after validation, before sending ---------- */
  function onSource(n, e) {
    const form = formOf(n);
    if (!form || form.dataset.ctBusy === '1') return;

    const row = e?.source?.rows?.[0];
    if (!row) return;

    const capEl = form.querySelector("input[name='captcha']");
    if ((capEl && !capEl.value.trim()) || (form.dataset.ctCaptcha === 'required' && !capEl)) {          // empty captcha -> do not send
      toast(form, n, msg(form, 'captchaEmpty'), 'error');
      capEl?.focus();
      return;
    }

    const captcha = capEl?.value.trim() ?? '';
    const captchaid = form.querySelector("input[name='captchaid']")?.value ?? '';

    if (form.dataset.ctCaptcha === 'required' && !captchaid) {
      toast(form, n, msg(form, 'err'), 'error');
      refreshCaptcha(form);
      return;
    }
    setBusy(form, n, true);
    try {
      $bc.setSource(`edit.object${n}`, { value: JSON.stringify(row), captcha, captchaid });
    } catch (err) {
      setBusy(form, n, false);
      toast(form, n, msg(form, 'err'), 'error');
      console.warn('[ct] form source failed', err);
    }
  }

  /* ---------- OnProcessedEditObjectN: server response ---------- */
  async function onProcessed(n, e) {
    const form = formOf(n);
    if (!form) return;

    let id = null;
    try { id = Number((await e.response.json()).errorid); } catch (_) {}
    setBusy(form, n, false);

    if (id === 6) {                                   // success
      resetForm(form);
      const thanks = form.nextElementSibling;
      if (form.dataset.ctSuccess === 'panel' && thanks?.classList.contains('form-thanks')) {
        form.hidden = true;
        thanks.hidden = false;
      } else toast(form, n, msg(form, 'ok'), 'ok');
    } else if (id === 15) {                           // wrong captcha
      toast(form, n, msg(form, 'captchaWrong'), 'error');
      refreshCaptcha(form);                           // user data is kept
    } else {                                          // 4 and any other error
      toast(form, n, msg(form, 'err'), 'error');
      refreshCaptcha(form);
    }
  }

  /* ---------- register globals for BasisCore (1..MAX) ---------- */
  for (let n = 1; n <= MAX; n++) {
    window['onSource' + n] = e => onSource(n, e);
    window['OnProcessedEditObject' + n] = e => onProcessed(n, e);
    window['renderEditobject' + n] = () => {};
  }
  window.renderEditobject = () => {};
  document.addEventListener('submit', e => {
    if (e.target.matches('form.order-form[data-ct-schema]')) e.preventDefault();
  });
})();
