/* Dalu feedback form: sends what the visitor typed (and only that) to the developer's report service when "Send" is pressed. */
(() => {
  const form = document.getElementById('fb');
  if (!form) return;
  const status = document.getElementById('fb-status');
  const button = form.querySelector('button[type="submit"]');
  const msg = (key) => { status.textContent = form.dataset[key] || ''; status.dataset.state = key === 'ok' ? 'ok' : key === 'sending' ? '' : 'err'; };
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const f = new FormData(form);
    const text = String(f.get('text') || '').trim();
    if (text.length < 5 || text.length > 2000) { msg('bad'); form.elements.text.focus(); return; }
    button.disabled = true; msg('sending');
    try {
      const r = await fetch(form.dataset.url, {
        method: 'POST', headers: { 'content-type': 'application/json' }, credentials: 'omit', referrerPolicy: 'no-referrer',
        body: JSON.stringify({ kind: f.get('kind'), text, contact: String(f.get('contact') || '').slice(0, 120), version: String(f.get('version') || '').trim(), os: '', lang: form.dataset.lang, source: 'web', website: f.get('website') || '' }),
      });
      if (r.ok) { form.elements.text.value = ''; msg('ok'); }
      else msg(r.status === 429 ? 'many' : r.status === 503 || r.status === 404 ? 'notready' : r.status === 400 || r.status === 413 ? 'bad' : 'fail');
    } catch (err) { msg('fail'); }
    button.disabled = false;
  });
})();
