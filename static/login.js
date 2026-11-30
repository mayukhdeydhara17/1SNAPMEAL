(() => {
  const $ = id => document.getElementById(id);
  const form = $('loginForm'), email = $('email'), pw = $('password');
  const nameEl = $('name'), label = $('loginBtn').textContent;
  const btn = $('loginBtn'), msg = $('msg'), ball = $('ball'), face = $('ballFace');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // The avocado rolls a little with every character you type
  const spin = () => face.style.setProperty('--spin', ((email.value.length + pw.value.length) * 18) + 'deg');
  email.addEventListener('input', spin);
  pw.addEventListener('input', spin);

  // Show / hide password
  $('eye').addEventListener('click', e => {
    const show = pw.type === 'password';
    pw.type = show ? 'text' : 'password';
    e.currentTarget.classList.toggle('on', show);
    e.currentTarget.setAttribute('aria-pressed', show);
    e.currentTarget.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
  });

  function fail(text, fields) {
    msg.textContent = text;
    [nameEl, email, pw].forEach(f => f && f.classList.remove('bad'));
    fields.forEach(f => f.classList.add('bad'));
    form.classList.remove('shake'); void form.offsetWidth; form.classList.add('shake');
    (fields[0] || email).focus();
  }

  form.addEventListener('submit', async e => {
    e.preventDefault();
    msg.textContent = '';
    const em = email.value.trim(), pass = pw.value;
    if (nameEl && !nameEl.value.trim()) return fail('Please enter your name.', [nameEl]);
    if (!/^\S+@\S+\.\S+$/.test(em)) return fail('Please enter a valid email address.', [email]);
    if (!pass) return fail('Please enter your password.', [pw]);
    if (form.dataset.mode === 'signup' && pass.length < 8) return fail('Use at least 8 characters for your password.', [pw]);

    btn.disabled = true; btn.textContent = 'One moment…';
    try {
      const res = await fetch(form.dataset.endpoint, {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({name: nameEl ? nameEl.value.trim() : undefined, email: em, password: pass})
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || !data.ok) {
        btn.disabled = false; btn.textContent = label;
        return fail(data.error || 'Something went wrong. Please try again.', [email, pw]);
      }
      btn.textContent = form.dataset.success;
      btn.classList.add('done');
      ball.classList.add('go');
      setTimeout(() => { location.href = data.redirect || '/'; }, reduce ? 300 : 1300);
    } catch (err) {
      btn.disabled = false; btn.textContent = label;
      fail('Could not reach the server. Is the app running?', []);
    }
  });
})();
