(() => {
  const inputs = [...document.querySelectorAll('[data-guide-check]')];
  const progress = document.getElementById('guide-progress');
  const bar = document.getElementById('guide-progress-bar');
  if (!inputs.length || !progress || !bar) return;
  const key = 'talap-guide-progress-v4:' + location.pathname;
  let stored = [];
  try { stored = JSON.parse(localStorage.getItem(key) || '[]'); } catch (_) { /* private browsing */ }
  inputs.forEach(input => { input.checked = stored.includes(input.dataset.guideCheck); });
  function update() {
    const checked = inputs.filter(input => input.checked);
    progress.textContent = `${checked.length} / ${inputs.length}`;
    bar.style.width = `${100 * checked.length / inputs.length}%`;
    inputs.forEach(input => input.closest('li')?.classList.toggle('is-checked', input.checked));
    try { localStorage.setItem(key, JSON.stringify(checked.map(input => input.dataset.guideCheck))); } catch (_) { /* storage disabled */ }
  }
  inputs.forEach(input => input.addEventListener('change', update));
  update();
})();
