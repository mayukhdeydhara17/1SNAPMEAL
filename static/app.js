const $ = (id) => document.getElementById(id);
const form = $('mealForm'), foodInput = $('meal_image'), codeInput = $('barcode_image');
const urls = {};
let mealTouched = false;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/* ---------- Rolling (odometer) numbers ---------- */
function roll(el, value, { suffix = '', delay = 0 } = {}) {
  el.textContent = '';
  const text = value === null || value === undefined ? '—' : String(value);
  const root = document.createElement('i'); root.className = 'odo';
  const strips = []; let n = 0;
  for (const ch of text) {
    if (/\d/.test(ch)) {
      const col = document.createElement('i'); col.className = 'odo-col';
      const strip = document.createElement('i'); strip.className = 'odo-strip';
      for (let r = 0; r < 2; r++) for (let d = 0; d < 10; d++) { const c = document.createElement('i'); c.textContent = d; strip.appendChild(c); }
      strip.style.setProperty('--d', (delay + n * 90) + 'ms');
      col.appendChild(strip); root.appendChild(col);
      strips.push([strip, 10 + Number(ch)]); n++;      // lands on 2nd set => at least one full spin
    } else {
      const s = document.createElement('i'); s.className = 'odo-static'; s.textContent = ch; root.appendChild(s);
    }
  }
  el.appendChild(root);
  if (suffix) el.appendChild(document.createTextNode(suffix));
  requestAnimationFrame(() => requestAnimationFrame(() => strips.forEach(([s, i]) => s.style.setProperty('--i', i))));
}

/* ---------- Photo frames ---------- */
function resetOverlay(kind) {
  if (kind === 'food') { $('foodBox').classList.remove('show'); $('foodLabel').classList.remove('show'); $('palette').textContent = ''; $('foodMeta').textContent = ''; }
  else { $('codePoly').classList.remove('show'); $('codeLabel').classList.remove('show'); $('codeRoll').textContent = ''; $('codeMeta').textContent = ''; }
}
function showFrame(kind, file) {
  const frame = $(kind + 'Frame'), img = $(kind + 'Img');
  if (urls[kind]) { URL.revokeObjectURL(urls[kind]); delete urls[kind]; }
  if (file) { urls[kind] = URL.createObjectURL(file); img.src = urls[kind]; frame.classList.remove('hidden'); }
  else frame.classList.add('hidden');
  resetOverlay(kind);
  $('vision').classList.toggle('hidden', $('foodFrame').classList.contains('hidden') && $('codeFrame').classList.contains('hidden'));
  $('visionStatus').textContent = 'READY';
}
foodInput.addEventListener('change', () => showFrame('food', foodInput.files[0]));
codeInput.addEventListener('change', () => showFrame('code', codeInput.files[0]));
$('meal_text').addEventListener('change', () => { mealTouched = true; });

function placeLabel(el, x, y, text) {
  el.textContent = text;
  el.style.left = `calc(${Math.min(Math.max(x * 100, 0), 85)}% + 6px)`;
  el.style.top = `calc(${Math.min(Math.max(y * 100, 0), 90)}% + 6px)`;
  el.classList.remove('show'); void el.offsetWidth; el.classList.add('show');
}
function drawFood(v) {
  if (!v) return;
  const b = v.bbox, box = $('foodBox');
  box.setAttribute('x', b.x * 100); box.setAttribute('y', b.y * 100);
  box.setAttribute('width', b.w * 100); box.setAttribute('height', b.h * 100);
  box.classList.remove('show'); void box.getBoundingClientRect(); box.classList.add('show');
  placeLabel($('foodLabel'), b.x, b.y, v.method === 'color-segmentation' ? 'ESTIMATED FOOD REGION' : 'CENTRE GUESS (NO CLEAR REGION)');
  $('foodMeta').textContent = `${v.width}×${v.height}px · photo ${v.quality}`;
  const pal = $('palette'); pal.textContent = '';
  v.palette.forEach((c, i) => {
    const chip = document.createElement('div'); chip.className = 'chip'; chip.style.setProperty('--i', i);
    const dot = document.createElement('i'); dot.style.background = c.hex;
    chip.appendChild(dot); chip.appendChild(document.createTextNode(c.share + '%'));
    pal.appendChild(chip);
  });
}
function drawBarcode(bc) {
  const meta = $('codeMeta');
  if (!bc || !bc.polygon) { if (bc && bc.code) meta.textContent = 'typed manually'; return; }
  const poly = $('codePoly');
  poly.setAttribute('points', bc.polygon.map(([x, y]) => `${x * 100},${y * 100}`).join(' '));
  poly.classList.remove('show'); void poly.getBoundingClientRect(); poly.classList.add('show');
  const minX = Math.min(...bc.polygon.map((p) => p[0])), minY = Math.min(...bc.polygon.map((p) => p[1]));
  if (bc.code) {
    placeLabel($('codeLabel'), minX, Math.max(minY - 0.08, 0), (bc.type || 'BARCODE').replace('_', '-') + ' DECODED');
    meta.textContent = bc.type ? bc.type.replace('_', '-') : '';
    roll($('codeRoll'), bc.code);
  } else {
    placeLabel($('codeLabel'), minX, Math.max(minY - 0.08, 0), 'BARCODE FOUND, NOT READABLE');
    meta.textContent = 'try a sharper photo';
  }
}

/* ---------- Report ---------- */
function fillReport(r) {
  $('mealName').textContent = r.meal || 'Meal';
  $('tag').textContent = r.tag || 'ESTIMATE';
  roll($('calories'), r.calories ?? null);
  roll($('protein'), r.protein ?? null, { suffix: r.protein == null ? '' : 'g', delay: 150 });
  roll($('carbs'), r.carbs ?? null, { suffix: r.carbs == null ? '' : 'g', delay: 250 });
  roll($('fat'), r.fat ?? null, { suffix: r.fat == null ? '' : 'g', delay: 350 });
  $('reason').textContent = r.reason || 'Consider your overall dietary needs.';
  $('swap').textContent = r.swap || 'Choose a varied, balanced meal.';
  $('source').textContent = r.source || '';
  $('note').textContent = r.note || '';
  roll($('credits'), 10, { suffix: '', delay: 500 });
  $('credits').prepend(document.createTextNode('+'));
}
function fillBarcode(bc) {
  const card = $('barcodeResult'), stats = $('bcStats');
  if (!bc) { card.classList.add('hidden'); return; }
  card.classList.remove('hidden');
  const p = bc.product;
  if (p) {
    $('bcName').textContent = p.brand ? `${p.name} · ${p.brand}` : p.name;
    $('bcTag').textContent = p.tag;
    $('bcMsg').textContent = `Barcode ${bc.code}`;
    stats.classList.remove('hidden');
    roll($('bcKcal'), p.kcal);
    roll($('bcProtein'), p.protein, { suffix: p.protein == null ? '' : 'g', delay: 150 });
    roll($('bcCarbs'), p.carbs, { suffix: p.carbs == null ? '' : 'g', delay: 250 });
    roll($('bcFat'), p.fat, { suffix: p.fat == null ? '' : 'g', delay: 350 });
    roll($('bcSugars'), p.sugars, { suffix: p.sugars == null ? '' : 'g', delay: 450 });
    roll($('bcSalt'), p.salt, { suffix: p.salt == null ? '' : 'g', delay: 550 });
    $('bcReason').textContent = p.reason;
    $('bcSource').textContent = p.source;
    return;
  }
  stats.classList.add('hidden');
  $('bcTag').textContent = bc.code ? 'NO DETAILS' : 'NOT READ';
  $('bcName').textContent = bc.code ? bc.code : 'No barcode read';
  $('bcMsg').textContent = !bc.code
    ? 'No barcode could be read. Try a closer, sharper, well-lit photo with the bars roughly horizontal, or type the number.'
    : bc.lookup === 'not_found' ? 'Barcode read, but this product is not in the database.'
    : 'Barcode read, but the product lookup needs an internet connection and was unavailable.';
}

/* ---------- Submit ---------- */
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const btn = $('submitBtn'), status = $('status');
  btn.disabled = true; btn.textContent = 'Analysing…'; status.textContent = 'WORKING';
  const fd = new FormData(form);
  // barcode-only runs shouldn't also produce the default demo meal report
  if (!foodInput.files[0] && (codeInput.files[0] || $('barcode_text').value.trim()) && !mealTouched) fd.set('meal_text', '');
  ['food', 'code'].forEach(resetOverlay);
  const stages = [...document.querySelectorAll('.frame:not(.hidden) .stage')];
  stages.forEach((s) => s.classList.add('scanning'));
  $('visionStatus').textContent = stages.length ? 'SCANNING' : 'READY';
  try {
    const [response] = await Promise.all([fetch('/api/analyze', { method: 'POST', body: fd }), sleep(stages.length ? 1300 : 0)]);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Could not analyse this meal.');
    stages.forEach((s) => s.classList.remove('scanning'));
    $('visionStatus').textContent = stages.length ? 'COMPLETE' : 'READY';
    drawFood(data.vision); drawBarcode(data.barcode);
    $('empty').classList.add('hidden');
    $('result').classList.toggle('hidden', !data.report);
    if (data.report) fillReport(data.report);
    fillBarcode(data.barcode);
    status.textContent = 'COMPLETE';
  } catch (err) {
    stages.forEach((s) => s.classList.remove('scanning'));
    $('visionStatus').textContent = 'ERROR';
    alert(err.message); status.textContent = 'ERROR';
  } finally { btn.disabled = false; btn.textContent = '✨ Analyse my meal'; }
});
