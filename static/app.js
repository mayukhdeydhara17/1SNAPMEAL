
const $ = (id) => document.getElementById(id);

const form = $('mealForm');
const foodInput = $('meal_image');
const urls = {};

// Rolling (odometer) numbers: each digit scrolls up a 0-9 strip to its value.
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

function roll(el, value, suffix = '') {
  if (!el) return;

  if (value == null) {
    el.textContent = '—';
    return;
  }

  const text = `${value}${suffix}`;

  if (reduceMotion) {
    el.textContent = text;
    return;
  }

  const odo = document.createElement('span');
  odo.className = 'odo';
  odo.setAttribute('aria-label', text);

  const strips = [];

  [...text].forEach((ch, idx) => {
    if (/\d/.test(ch)) {
      const col = document.createElement('span');
      col.className = 'odo-col';
      col.setAttribute('aria-hidden', 'true');

      const strip = document.createElement('span');
      strip.className = 'odo-strip';
      strip.style.setProperty('--d', `${idx * 110}ms`);
      strip.style.setProperty('--i', 0);
      strip.style.display = 'block';

      for (let n = 0; n < 10; n++) {
        const i = document.createElement('i');
        i.textContent = n;
        strip.appendChild(i);
      }

      col.appendChild(strip);
      odo.appendChild(col);
      strips.push([strip, Number(ch)]);
    } else {
      const s = document.createElement('i');
      s.className = 'odo-static';
      s.textContent = ch;
      s.setAttribute('aria-hidden', 'true');
      odo.appendChild(s);
    }
  });

  el.textContent = '';
  el.appendChild(odo);

  // Next frame: move each strip to its digit so the CSS transition rolls it.
  requestAnimationFrame(() => requestAnimationFrame(() => {
    strips.forEach(([strip, digit]) => strip.style.setProperty('--i', digit));
  }));
}

function resetOverlay() {
  $('foodBox')?.classList.remove('show');
  $('foodLabel')?.classList.remove('show');

  if ($('palette')) $('palette').textContent = '';
  if ($('foodMeta')) $('foodMeta').textContent = '';
}

function showFrame(file) {
  const frame = $('foodFrame');
  const img = $('foodImg');

  if (!frame || !img) return;

  if (urls.food) {
    URL.revokeObjectURL(urls.food);
    delete urls.food;
  }

  if (file) {
    urls.food = URL.createObjectURL(file);
    img.src = urls.food;
    frame.classList.remove('hidden');
  } else {
    frame.classList.add('hidden');
  }

  resetOverlay();

  $('vision')?.classList.toggle('hidden', !file);

  if ($('visionStatus')) {
    $('visionStatus').textContent = 'READY';
  }
}

if (foodInput) {
  foodInput.addEventListener('change', () => {
    showFrame(foodInput.files[0]);
  });
}


// ---------- Chef Guava: scolding food coach ----------
let scoldIndex = 0;
let currentScolds = [];

// Typewriter effect. Each element keeps its own timer so several
// speech bubbles on the page never interfere with each other.
function typeInto(el, text) {
  if (!el) return;

  clearInterval(el._typeTimer);

  if (reduceMotion) {
    el.textContent = text;
    el.classList.remove('typing');
    return;
  }

  el.textContent = '';
  el.classList.add('typing');

  let n = 0;

  el._typeTimer = setInterval(() => {
    n += 1;
    el.textContent = text.slice(0, n);

    if (n >= text.length) {
      clearInterval(el._typeTimer);
      el.classList.remove('typing');
    }
  }, 22);
}

function renderCoach(coach) {
  const box = $('coach');

  if (!box) return;

  if (!coach) {
    box.classList.add('hidden');
    return;
  }

  // Restart the roll-in animations for every new analysis.
  box.classList.add('hidden');
  void box.offsetWidth;
  box.classList.remove('hidden');

  box.classList.remove('proud', 'suspicious', 'furious');
  box.classList.add(coach.mood || 'suspicious');

  $('coachMood').textContent = `${coach.emoji || ''} ${coach.verdict || ''}`.trim();

  currentScolds = coach.scolds || [];
  scoldIndex = 0;
  typeInto($('bubble'), currentScolds[0] || 'Hmm, let me think about that plate...');

  const list = $('fixes');
  list.textContent = '';

  (coach.fixes || []).forEach((fix, i) => {
    const li = document.createElement('li');
    li.textContent = fix;
    li.style.setProperty('--i', i);
    list.appendChild(li);
  });

  const again = $('roastBtn');
  if (again) again.classList.toggle('hidden', currentScolds.length < 2);
}

$('roastBtn')?.addEventListener('click', () => {
  if (!currentScolds.length) return;

  scoldIndex = (scoldIndex + 1) % currentScolds.length;
  typeInto($('bubble'), currentScolds[scoldIndex]);
});

function fillReport(data) {
  $('mealName').textContent = data.meal || 'Meal';
  $('tag').textContent = data.tag || 'ESTIMATE';

  roll($('calories'), data.calories);
  roll($('protein'), data.protein, 'g');
  roll($('carbs'), data.carbs, 'g');
  roll($('fat'), data.fat, 'g');

  $('reason').textContent =
    data.reason || 'Consider your overall dietary needs.';

  $('swap').textContent =
    data.swap || 'Choose a varied, balanced meal.';

  $('source').textContent = data.source || '';
  $('note').textContent = data.note || '';

  const pic = $('mealPic');

  if (pic) {
    pic.classList.add('hidden');

    if (data.image) {
      pic.src = data.image;
      pic.alt = data.meal || 'Meal';
      pic.classList.remove('hidden');
    }
  }

  if ($('fact')) {
    $('fact').textContent = data.fact || '';
  }

  $('factBox')?.classList.toggle('hidden', !data.fact);

  if ($('credits')) {
    $('credits').textContent = '+10';
  }

  renderCoach(data.coach);

  $('empty')?.classList.add('hidden');

  const result = $('result');
  if (result) {
    result.classList.add('hidden');
    void result.offsetWidth; // restart the roll-in animation
    result.classList.remove('hidden');
  }
}

if (form) {
  form.addEventListener('submit', async (event) => {
    event.preventDefault();

    const btn = $('submitBtn');
    const status = $('status');

    if (!btn || !status) return;

    btn.disabled = true;
    btn.textContent = 'Analysing...';
    status.textContent = 'WORKING';

    try {
      const response = await fetch('/api/analyze', {
        method: 'POST',
        body: new FormData(form)
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Could not analyse this meal.');
      }

      fillReport(data);
      status.textContent = 'COMPLETE';

    } catch (error) {
      console.error(error);
      alert(error.message);
      status.textContent = 'ERROR';

    } finally {
      btn.disabled = false;
      btn.textContent = '✨ Analyse my meal';
    }
  });
}
