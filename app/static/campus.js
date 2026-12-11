/* University identity badges: if the remote mark is unavailable, show the local monogram. */
document.querySelectorAll('img[data-uni-logo]').forEach((img) => {
  const markLoaded = () => { img.dataset.logoStatus = 'loaded'; };
  const markFailed = () => { img.dataset.logoStatus = 'failed'; };
  img.addEventListener('load', markLoaded);
  img.addEventListener('error', markFailed);
  if (img.complete) (img.naturalWidth ? markLoaded : markFailed)();
});
(() => {
  'use strict';
  const input = document.getElementById('university-search');
  const grid = document.getElementById('university-grid');
  if (input && grid) {
    const cards = [...grid.querySelectorAll('[data-university]')];
    const filters = [...document.querySelectorAll('.v5-dir-filters button[data-city]')];
    const direction = document.getElementById('directory-interest');
    const housing = document.getElementById('directory-housing');
    const resultCount = document.getElementById('university-count');
    const empty = document.getElementById('university-empty');
    let city = 'all';
    // Normalize common Kazakh/Russian variants: Қорқыт ↔ Коркыт, Қызылорда ↔ Кызылорда.
    const normalize = text => String(text || '').toLocaleLowerCase().normalize('NFKC').replace(/[қ]/g,'к').replace(/[ұү]/g,'у').replace(/[ө]/g,'о').replace(/[ә]/g,'а').replace(/[і]/g,'и').replace(/[ң]/g,'н').replace(/[ғ]/g,'г');
    const index = cards.map(card => ({card, search: normalize(card.dataset.university),
      interests: card.dataset.interests.split(' ')}));
    function update() {
      const query = normalize(input.value.trim());
      let count = 0;
      for (const {card, search, interests} of index) {
        const shown = (city === 'all' || card.dataset.city === city) && search.includes(query) &&
          (!direction.value || interests.includes(direction.value)) && (!housing.checked || card.hasAttribute('data-housing'));
        card.hidden = !shown;
        if (shown) count += 1;
      }
      resultCount.textContent = count + ' нәтиже';
      empty.hidden = count > 0;
    }
    input.addEventListener('input',update);
    filters.forEach(button => button.addEventListener('click', () => {
      city = button.dataset.city;
      filters.forEach(filter => {
        filter.classList.toggle('active', filter === button);
        filter.setAttribute('aria-pressed', String(filter === button));
      });
      update();
    }));
    const params = new URLSearchParams(window.location.search);
    input.value = (params.get('q') || '').slice(0, 70);
    direction.value = [...direction.options].some(option => option.value === params.get('interest')) ? params.get('interest') : '';
    for (const control of [direction, housing]) {
      control.disabled = false;
      control.addEventListener('change', update);
    }
    update();

    const compare = document.getElementById('directory-compare');
    const options = [...grid.querySelectorAll('[data-compare-name]')];
    const compareStatus = compare.querySelector('[role="status"]');
    const compareSchools = document.getElementById('directory-compare-schools');
    const submit = compare.querySelector('[type="submit"]');
    function renderComparison() {
      const chosen = options.filter(option => option.checked);
      const count = chosen.length;
      compare.hidden = count === 0;
      options.forEach(option => { option.disabled = count >= 3 && !option.checked; });
      submit.disabled = count < 2;
      submit.textContent = count >= 2 ? count + ' ЖОО-ны салыстыру' : 'Салыстыру';
      compareStatus.textContent = count === 1 ? 'Тағы бір ЖОО таңда' : count + ' ЖОО таңдалды';
      compareSchools.textContent = chosen.map(option => option.dataset.compareName).join(' · ');
    }
    options.forEach(option => {
      option.closest('label').hidden = false;
      option.addEventListener('change', renderComparison);
    });
    compare.addEventListener('reset', () => {
      const firstVisible = options.find(option => option.closest('article')?.hidden === false);
      requestAnimationFrame(() => {
        renderComparison();
        (firstVisible || input).focus();
      });
    });
    window.addEventListener('pageshow', renderComparison);
    renderComparison();
  }
  const note=document.getElementById('campus-note');
  if (note) {
    const key='talap-v5-private-campus-note';const status=document.getElementById('campus-note-status');
    try{note.value=localStorage.getItem(key)||'';}catch{}
    note.addEventListener('input',()=>{try{localStorage.setItem(key,note.value.slice(0,1000));status.textContent='✓ Жазба тек осы браузерде сақталды.';}catch{status.textContent='Бұл браузер сақтау функциясын қолдамайды.';}});
  }
})();
