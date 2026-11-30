const form = document.getElementById('mealForm');
const fileInput = document.getElementById('meal_image');
const previewWrap = document.getElementById('previewWrap');
const preview = document.getElementById('preview');
fileInput.addEventListener('change', () => {
  const file = fileInput.files[0];
  if (!file) { previewWrap.classList.add('hidden'); return; }
  preview.src = URL.createObjectURL(file);
  previewWrap.classList.remove('hidden');
});
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const btn = document.getElementById('submitBtn');
  const status = document.getElementById('status');
  btn.disabled = true; btn.textContent = 'Analysing…'; status.textContent = 'WORKING';
  try {
    const response = await fetch('/api/analyze', {method:'POST', body:new FormData(form)});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Could not analyse this meal.');
    document.getElementById('empty').classList.add('hidden');
    document.getElementById('result').classList.remove('hidden');
    document.getElementById('mealName').textContent = data.meal || 'Meal';
    document.getElementById('tag').textContent = data.tag || 'ESTIMATE';
    document.getElementById('calories').textContent = data.calories ?? '—';
    document.getElementById('protein').textContent = (data.protein ?? '—') + 'g';
    document.getElementById('carbs').textContent = (data.carbs ?? '—') + 'g';
    document.getElementById('fat').textContent = (data.fat ?? '—') + 'g';
    document.getElementById('reason').textContent = data.reason || 'Consider your overall dietary needs.';
    document.getElementById('swap').textContent = data.swap || 'Choose a varied, balanced meal.';
    document.getElementById('source').textContent = data.source || '';
    document.getElementById('note').textContent = data.note || '';
    document.getElementById('credits').textContent = '+10';
    status.textContent = 'COMPLETE';
  } catch(err) { alert(err.message); status.textContent = 'ERROR'; }
  finally { btn.disabled = false; btn.textContent = '✨ Analyse my meal'; }
});
