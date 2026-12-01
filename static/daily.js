// SnapMeal - Daily health check-in.
// Relies on roll() and typeInto() from app.js (loaded first).
// Readings are kept in this browser only (localStorage).

(() => {
  const grid = document.getElementById('vitals');
  if (!grid) return;

  const $ = (id) => document.getElementById(id);
  const STORE_KEY = 'snapmeal_daily_v1';
  const noMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---------------------------------------------------------------
  // What to check every day. Ranges are general adult guidelines.
  // Each check returns [level, short message, tip] where level is
  // 'ok' | 'watch' | 'alert'.
  // ---------------------------------------------------------------
  const BAD = ['watch', 'That number looks off. Double-check the reading.', 'Re-measure and enter it again.'];

  const VITALS = [
    {
      id: 'spo2', icon: '🫁', name: 'Oxygen (SpO₂)', unit: '%', min: 50, max: 100, step: 1, ph: '97',
      range: 'Usual: 95–100%',
      how: 'Rest for 5 minutes, keep your hand warm and still, clip a pulse oximeter on a clean fingertip (no nail polish). If your doctor gave you a different target, follow theirs.',
      check: (v) =>
        v >= 95 ? ['ok', 'Oxygen looks healthy.'] :
        v >= 93 ? ['watch', 'Slightly low.', 'Sit upright, breathe slowly for a few minutes and recheck. If it stays under 95%, tell your doctor.'] :
        ['alert', 'Low oxygen reading.', 'Recheck after resting. If it stays at 92% or below, or you feel breathless, get medical help promptly.']
    },
    {
      id: 'pulse', icon: '💓', name: 'Resting heart rate', unit: 'bpm', min: 20, max: 250, step: 1, ph: '72',
      range: 'Usual: 60–100 bpm',
      how: 'Sit quietly for 5 minutes. Count the beats at your wrist for 30 seconds and double it, or read it from a watch or oximeter.',
      check: (v) =>
        v >= 60 && v <= 100 ? ['ok', 'Resting pulse is in the usual range.'] :
        v >= 50 && v < 60 ? ['watch', 'A little low.', 'Fine for very fit people. If you feel dizzy or faint, mention it to a doctor.'] :
        v > 100 && v <= 120 ? ['watch', 'A little fast.', 'Rest, drink water and cut back on caffeine, then recheck in 10 minutes.'] :
        ['alert', v < 50 ? 'Pulse is quite low.' : 'Pulse is quite high at rest.', 'Recheck after resting. If it stays like this, or you have chest pain, dizziness or breathlessness, get medical help.']
    },
    {
      id: 'bp', icon: '🩸', name: 'Blood pressure', unit: 'mmHg', two: true, ph: ['120', '80'],
      range: 'Usual: under 120 / 80',
      how: 'Sit with your back supported and feet flat, arm at heart level. Rest 5 minutes, no talking, and measure before coffee. Enter top number (systolic) then bottom (diastolic).',
      check: (s, d) => {
        if (s == null || d == null) return ['watch', 'Add both numbers (top and bottom).', 'Enter the top and bottom reading.'];
        if (s < 60 || s > 260 || d < 30 || d > 160 || d >= s) return BAD;
        if (s >= 180 || d >= 120) return ['alert', 'Very high reading.', 'Rest 5 minutes and measure again. If it is still this high, contact a doctor today. With chest pain, severe headache or weakness, call emergency services.'];
        if (s < 80) return ['alert', 'Very low reading.', 'Sit or lie down, drink water and recheck. If you feel faint or unwell, get medical help.'];
        if (s < 90 || d < 60) return ['watch', 'On the low side.', 'Stand up slowly, drink enough water and recheck later. Tell a doctor if you often feel dizzy.'];
        if (s < 120 && d < 80) return ['ok', 'Blood pressure looks good.'];
        return ['watch', 'Above the ideal range.', 'Cut back on salt, move more, and recheck on a few different days. If it stays at 130/80 or higher, talk to a doctor.'];
      }
    },
    {
      id: 'temp', icon: '🌡️', name: 'Temperature', unit: '°C or °F', min: 30, max: 115, step: 0.1, ph: '36.8',
      range: 'Usual: 36.0–37.5 °C',
      how: 'Use an oral or underarm thermometer, not right after a hot drink or exercise. Type °C or °F and we will work it out.',
      check: (raw) => {
        const c = raw > 45 ? Math.round(((raw - 32) * 5 / 9) * 10) / 10 : raw;
        if (c < 30 || c > 45) return BAD;
        const shown = raw > 45 ? ` (${c} °C)` : '';
        if (c >= 36 && c <= 37.5) return ['ok', `Temperature is normal${shown}.`];
        if (c >= 39) return ['alert', `High fever${shown}.`, 'Rest, drink fluids and contact a doctor, especially if it lasts or you feel very unwell.'];
        if (c < 35) return ['alert', `Low temperature${shown}.`, 'Warm up, recheck, and get medical help if it stays low or you feel unwell.'];
        if (c > 37.5) return ['watch', `Slightly warm or feverish${shown}.`, 'Rest, drink fluids and recheck in a few hours. See a doctor if it lasts more than 2–3 days.'];
        return ['watch', `A little cool${shown}.`, 'Warm up and recheck in a while.'];
      }
    },
    {
      id: 'glucose', icon: '🍬', name: 'Blood sugar (optional)', unit: 'mg/dL', min: 20, max: 600, step: 1, ph: '90',
      range: 'Fasting: 70–99 mg/dL',
      how: 'Check fasting (8+ hours without food) with a glucometer. If you have diabetes, your own targets from your doctor come first.',
      check: (v) =>
        v >= 70 && v <= 99 ? ['ok', 'Fasting sugar is in the usual range.'] :
        v < 54 ? ['alert', 'Very low sugar.', 'Take fast sugar (juice or glucose) now, recheck in 15 minutes and get help if you feel confused or faint.'] :
        v < 70 ? ['watch', 'On the low side.', 'If you feel shaky or sweaty, take a quick sugar source and recheck in 15 minutes.'] :
        v >= 250 ? ['alert', 'Very high sugar.', 'Drink water and contact your doctor today, especially with thirst, vomiting or drowsiness.'] :
        v >= 126 ? ['watch', 'Above the fasting range.', 'Repeat on another morning and talk to your doctor. Go easy on sweets and refined carbs.'] :
        ['watch', 'On the higher side.', 'Favour fibre, protein and walking after meals, and mention it at your next check-up.']
    },
    {
      id: 'weight', icon: '⚖️', name: 'Weight', unit: 'kg', min: 10, max: 300, step: 0.1, ph: '65',
      range: 'Trend matters most',
      how: 'Weigh yourself at the same time each day, ideally in the morning after using the toilet, in similar clothes.',
      check: (v, ctx) => {
        if (ctx.prevWeight && Math.abs(v - ctx.prevWeight) >= 2) {
          return ['watch', `Changed by ${Math.abs(v - ctx.prevWeight).toFixed(1)} kg since last time.`, 'Big daily swings are often water or a different scale. Recheck tomorrow and watch the weekly trend.'];
        }
        return ['ok', 'Logged. Trends matter more than single days.'];
      }
    },
    {
      id: 'water', icon: '💧', name: 'Water today', unit: 'litres', min: 0, max: 10, step: 0.1, ph: '2',
      range: 'Aim for about 2 L',
      how: 'Add up all water you drank today. Needs vary with weather, activity and health, so follow your doctor if you have a limit.',
      check: (v) =>
        v >= 2 ? ['ok', 'Well hydrated.'] :
        ['watch', v < 1 ? 'Very little water so far.' : 'A bit low on water.', 'Keep a bottle nearby and sip regularly. Pale yellow urine is a good sign.']
    },
    {
      id: 'sleep', icon: '😴', name: 'Sleep last night', unit: 'hours', min: 0, max: 24, step: 0.5, ph: '7.5',
      range: 'Adults: 7–9 hours',
      how: 'Count the hours you actually slept, not the time you spent in bed.',
      check: (v) =>
        v >= 7 && v <= 9 ? ['ok', 'Great sleep.'] :
        v > 9 ? ['watch', 'More than usual.', 'Occasional long sleeps are fine. If you are tired every day, mention it to a doctor.'] :
        ['watch', v < 5 ? 'Very short sleep.' : 'A bit short on sleep.', 'Aim for a fixed bedtime, no screens for 30 minutes before bed, and go easy on late caffeine.']
    },
    {
      id: 'steps', icon: '👟', name: 'Steps today', unit: 'steps', min: 0, max: 100000, step: 1, ph: '7000',
      range: 'Aim for 7,000+',
      how: 'Read it from your phone or watch step counter at the end of the day.',
      check: (v) =>
        v >= 7000 ? ['ok', 'Nicely active.'] :
        ['watch', v < 3000 ? 'Very few steps today.' : 'Almost there.', 'Try a 10-minute walk after each meal. Small walks add up fast.']
    },
    {
      id: 'mood', icon: '🙂', name: 'Mood', unit: '1–5', min: 1, max: 5, step: 1, ph: '4',
      range: '1 = low, 5 = great',
      how: 'Rate how you felt today overall. There is no wrong answer.',
      check: (v) =>
        v >= 4 ? ['ok', 'Feeling good.'] :
        v === 3 ? ['watch', 'Feeling so-so.', 'A walk, some sunlight or a chat with a friend can lift a flat day.'] :
        ['watch', 'Feeling low.', 'Low days happen. Talk to someone you trust, and if it lasts two weeks or more, consider speaking with a doctor or counsellor.']
    }
  ];

  // ---------------------------------------------------------------
  // Storage (this browser only)
  // ---------------------------------------------------------------
  function load() {
    try { return JSON.parse(localStorage.getItem(STORE_KEY)) || {}; }
    catch { return {}; }
  }

  function save(data) {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(data)); }
    catch { /* storage may be blocked; the scan still works */ }
  }

  const dayKey = (d = new Date()) =>
    `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

  function streakOf(data) {
    let n = 0;
    const d = new Date();
    if (!data[dayKey(d)]) d.setDate(d.getDate() - 1); // today not logged yet
    while (data[dayKey(d)]) { n += 1; d.setDate(d.getDate() - 1); }
    return n;
  }

  function prevWeight(data) {
    const today = dayKey();
    const days = Object.keys(data).filter((k) => k < today && data[k].v && data[k].v.weight != null).sort();
    return days.length ? data[days[days.length - 1]].v.weight : null;
  }

  // ---------------------------------------------------------------
  // Build the cards
  // ---------------------------------------------------------------
  const saved = load()[dayKey()];

  VITALS.forEach((v, i) => {
    const card = document.createElement('div');
    card.className = 'vital';
    card.id = `vital-${v.id}`;
    card.style.setProperty('--i', i);

    const inputs = v.two
      ? `<div class="bp-row">
           <input type="number" inputmode="numeric" id="d_${v.id}_sys" aria-label="${v.name} top number" placeholder="${v.ph[0]}" min="60" max="260" step="1">
           <span>/</span>
           <input type="number" inputmode="numeric" id="d_${v.id}_dia" aria-label="${v.name} bottom number" placeholder="${v.ph[1]}" min="30" max="160" step="1">
         </div>`
      : `<input type="number" inputmode="decimal" id="d_${v.id}" aria-label="${v.name}" placeholder="${v.ph}" min="${v.min}" max="${v.max}" step="${v.step}">`;

    card.innerHTML = `
      <div class="vital-top"><span class="vital-icon">${v.icon}</span><b>${v.name}</b></div>
      <div class="vital-range">${v.range}</div>
      <div class="vital-input">${inputs}<small>${v.unit}</small></div>
      <details class="vital-how"><summary>How to check</summary><p>${v.how}</p></details>
      <div class="vstat" aria-live="polite"></div>
      <p class="vital-msg"></p>`;
    grid.appendChild(card);
  });

  function setValues(vals) {
    if (!vals) return;
    VITALS.forEach((v) => {
      if (v.two) {
        if (vals.bp) {
          $(`d_${v.id}_sys`).value = vals.bp[0] ?? '';
          $(`d_${v.id}_dia`).value = vals.bp[1] ?? '';
        }
      } else if (vals[v.id] != null) {
        $(`d_${v.id}`).value = vals[v.id];
      }
    });
  }

  function readValues() {
    const num = (id) => {
      const raw = $(id).value.trim();
      if (raw === '') return null;
      const n = Number(raw);
      return Number.isFinite(n) ? n : null;
    };

    const out = {};
    VITALS.forEach((v) => {
      if (v.two) {
        const s = num(`d_${v.id}_sys`), d = num(`d_${v.id}_dia`);
        if (s != null || d != null) out.bp = [s, d];
      } else {
        const n = num(`d_${v.id}`);
        if (n != null) out[v.id] = n;
      }
    });
    return out;
  }

  // ---------------------------------------------------------------
  // Streak + 7-day dots
  // ---------------------------------------------------------------
  function renderStreak(data) {
    const n = streakOf(data);
    roll($('dStreak'), n, n === 1 ? '\u00a0day' : '\u00a0days');
    $('streakChip').classList.toggle('hidden', n === 0);
  }

  function renderDots(data) {
    const wrap = $('dayDots');
    wrap.textContent = '';
    const letters = ['S', 'M', 'T', 'W', 'T', 'F', 'S'];

    for (let back = 6; back >= 0; back--) {
      const d = new Date();
      d.setDate(d.getDate() - back);
      const rec = data[dayKey(d)];

      const dot = document.createElement('span');
      dot.className = 'dot';
      dot.style.setProperty('--i', 6 - back);
      dot.textContent = letters[d.getDay()];
      if (rec) dot.classList.add(rec.worst === 'alert' ? 'alert' : 'logged');
      if (back === 0) dot.classList.add('today');
      dot.title = rec ? `${dayKey(d)}: ${rec.ok}/${rec.entered} in range` : `${dayKey(d)}: not logged`;
      wrap.appendChild(dot);
    }
  }

  // ---------------------------------------------------------------
  // The scan
  // ---------------------------------------------------------------
  const LEVEL = { ok: 0, watch: 1, alert: 2 };
  const LABEL = { ok: 'IN RANGE', watch: 'KEEP AN EYE', alert: 'CHECK WITH A DOCTOR' };
  const pick = (a) => a[Math.floor(Math.random() * a.length)];

  function evaluate(vals, ctx) {
    const results = [];
    VITALS.forEach((v) => {
      let r = null;
      if (v.two) {
        if (vals.bp) r = v.check(vals.bp[0], vals.bp[1]);
      } else if (vals[v.id] != null) {
        r = (vals[v.id] < v.min || vals[v.id] > v.max) ? BAD : v.check(vals[v.id], ctx);
      }
      if (r) results.push({ v, level: r[0], msg: r[1], tip: r[2] || '' });
    });
    return results;
  }

  function paintCard(res) {
    const card = $(`vital-${res.v.id}`);
    card.dataset.level = res.level;
    card.querySelector('.vstat').textContent = LABEL[res.level];
    card.querySelector('.vital-msg').textContent = res.msg;
    card.classList.remove('pop');
    void card.offsetWidth;
    card.classList.add('pop');
  }

  function clearCards() {
    document.querySelectorAll('.vital').forEach((c) => {
      delete c.dataset.level;
      c.querySelector('.vstat').textContent = '';
      c.querySelector('.vital-msg').textContent = '';
      c.classList.remove('pop');
    });
  }

  function showSummary(results, data) {
    const entered = results.length;
    const okCount = results.filter((r) => r.level === 'ok').length;
    const worst = results.reduce((w, r) => (LEVEL[r.level] > LEVEL[w] ? r.level : w), 'ok');

    $('dailyResult').classList.remove('hidden');
    roll($('dScore'), okCount, `/${entered}`);

    const box = $('dCoach');
    box.classList.remove('proud', 'suspicious', 'furious', 'serious');

    let line, mood, verdict, fixes;
    const names = (lvl) => results.filter((r) => r.level === lvl).map((r) => r.v.name.replace(' (optional)', ''));
    const join = (a) => (a.length > 1 ? `${a.slice(0, -1).join(', ')} and ${a[a.length - 1]}` : a[0]);

    if (worst === 'alert') {
      box.classList.add('serious');
      mood = '🚨'; verdict = 'PLEASE READ THIS';
      line = `No jokes this time: ${join(names('alert'))} looks outside the usual safe range. Rest for 5 minutes and recheck. If it stays that way or you feel unwell, please contact a doctor. Chest pain or trouble breathing? Call emergency services right away (112 in India).`;
    } else if (worst === 'watch') {
      box.classList.add('suspicious');
      mood = '🤨'; verdict = 'MOSTLY GOOD, SOME SIDE-EYE';
      line = `Mostly fine, but ${join(names('watch'))} gave me the side-eye. Nothing scary, just small fixes below.`;
    } else {
      box.classList.add('proud');
      mood = '😇'; verdict = 'ALL CLEAR';
      line = pick([
        'Every number is in range. Your body just sent you a thank-you note. See you tomorrow!',
        'Look at those numbers! Your doctor would frame this. Same time tomorrow?'
      ]);
    }

    $('dMood').textContent = `${mood} ${verdict}`;
    typeInto($('dBubble'), line);

    const sorted = results.filter((r) => r.level !== 'ok' && r.tip)
      .sort((a, b) => LEVEL[b.level] - LEVEL[a.level]);
    fixes = sorted.slice(0, 4).map((r) => `${r.v.name}: ${r.tip}`);
    if (!fixes.length) {
      fixes = [
        'Check at the same time tomorrow so your numbers are easy to compare.',
        'Keep up the water and walking habit.',
        'Scan a meal above and let Chef Guava judge your plate.'
      ];
    }

    const list = $('dFixes');
    list.textContent = '';
    fixes.forEach((f, i) => {
      const li = document.createElement('li');
      li.textContent = f;
      li.style.setProperty('--i', i);
      list.appendChild(li);
    });
    $('dSub').textContent = sorted.length ? 'WHAT TO DO' : 'KEEP IT UP';

    renderStreak(data);
    renderDots(data);

    box.classList.add('hidden');
    void box.offsetWidth;
    box.classList.remove('hidden');
  }

  let busy = false;

  $('scanBtn').addEventListener('click', () => {
    if (busy) return;

    const vals = readValues();
    const data = load();
    const results = evaluate(vals, { prevWeight: prevWeight(data) });

    clearCards();

    if (!results.length) {
      $('dailyResult').classList.remove('hidden');
      $('dCoach').classList.remove('proud', 'serious', 'furious');
      $('dCoach').classList.add('suspicious');
      $('dMood').textContent = '🤨 NOTHING TO SCAN';
      typeInto($('dBubble'), 'I can scan a lot of things, but not thin air. Enter at least one number above and try again.');
      $('dFixes').textContent = '';
      $('dSub').textContent = '';
      roll($('dScore'), 0, '/0');
      renderStreak(data);
      renderDots(data);
      return;
    }

    busy = true;
    $('scanBtn').disabled = true;
    $('scanBtn').textContent = 'Scanning…';
    $('dStatus').textContent = 'SCANNING';
    $('vitalsWrap').classList.add('scanning');

    const finish = () => {
      $('vitalsWrap').classList.remove('scanning');

      const okCount = results.filter((r) => r.level === 'ok').length;
      const worst = results.reduce((w, r) => (LEVEL[r.level] > LEVEL[w] ? r.level : w), 'ok');
      data[dayKey()] = { v: vals, ok: okCount, entered: results.length, worst };
      save(data);

      results.forEach((res, i) => {
        setTimeout(() => paintCard(res), noMotion ? 0 : i * 130);
      });

      setTimeout(() => {
        showSummary(results, data);
        busy = false;
        $('scanBtn').disabled = false;
        $('scanBtn').textContent = '🩺 Run my daily scan';
        $('dStatus').textContent = 'COMPLETE';
      }, noMotion ? 0 : results.length * 130 + 250);
    };

    setTimeout(finish, noMotion ? 0 : 1500);
  });

  $('clearBtn').addEventListener('click', () => {
    document.querySelectorAll('.vital input').forEach((i) => { i.value = ''; });
    clearCards();
    $('dailyResult').classList.add('hidden');
    $('dStatus').textContent = 'READY';
  });

  // First paint
  setValues(saved && saved.v);
  renderStreak(load());
})();
