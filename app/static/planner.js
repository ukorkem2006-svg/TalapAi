(() => {
  'use strict';

  function readSet(key) {
    try {
      const values = JSON.parse(localStorage.getItem(key) || '[]');
      return new Set(Array.isArray(values) ? values.filter(value => typeof value === 'string') : []);
    } catch {
      return new Set();
    }
  }

  function writeSet(key, values) {
    try {
      localStorage.setItem(key, JSON.stringify([...values]));
      return true;
    } catch {
      return false;
    }
  }

  const bookmarkButtons = [...document.querySelectorAll('[data-bookmark]')];
  const savedForm = document.getElementById('saved-comparison');
  if (bookmarkButtons.length) {
    const key = 'talap-saved-universities';
    const savedCards = [...document.querySelectorAll('[data-saved-school]')];
    const bookmarkStatus = document.querySelector('[data-bookmark-status], #saved-status');
    const compareSubmit = document.getElementById('saved-submit');
    const empty = document.getElementById('saved-empty');
    const choices = savedCards.map(card => card.querySelector('input'));
    let saved = readSet(key);

    function updateComparison() {
      const count = choices.filter(choice => choice.checked).length;
      compareSubmit.disabled = count < 2;
      choices.forEach(choice => { choice.disabled = choice.closest('[hidden]') !== null || (count >= 3 && !choice.checked); });
    }

    function renderBookmarks() {
      bookmarkButtons.forEach(button => {
        const active = saved.has(button.dataset.bookmark);
        button.hidden = false;
        if (!button.hasAttribute('data-remove-bookmark')) {
          button.setAttribute('aria-pressed', String(active));
          button.querySelector('span').textContent = active ? '★' : '☆';
        }
      });
      if (!savedForm) return;
      let count = 0;
      savedCards.forEach((card, index) => {
        card.hidden = !saved.has(card.dataset.savedSchool);
        if (card.hidden) choices[index].checked = false;
        else count += 1;
      });
      savedForm.hidden = !count;
      empty.hidden = count > 0;
      updateComparison();
    }

    bookmarkButtons.forEach(button => button.addEventListener('click', () => {
      const slug = button.dataset.bookmark;
      const removing = saved.delete(slug);
      if (!removing) saved.add(slug);
      const stored = writeSet(key, saved);
      bookmarkStatus.hidden = stored && Boolean(savedForm);
      bookmarkStatus.textContent = !stored ? 'Таңдаулыларды осы браузерде сақтау мүмкін болмады.'
        : removing ? 'Университет таңдаулылардан өшірілді.' : 'Университет таңдаулыларға қосылды.';
      renderBookmarks();
      if (savedForm && removing) {
        document.querySelector('#saved-universities .portal-panel-heading a').focus();
      }
    }));
    savedForm?.addEventListener('change', updateComparison);
    window.addEventListener('storage', event => {
      if (event.key === key || event.key === null) {
        saved = readSet(key);
        renderBookmarks();
      }
    });
    renderBookmarks();
  }

  const steps = [...document.querySelectorAll('[data-plan-step]')];
  if (steps.length) {
    const key = 'talap-planner-progress';
    const progress = document.getElementById('planner-progress');
    const count = document.getElementById('planner-count');
    const status = document.getElementById('planner-storage-status');
    const initial = readSet(key);

    function renderProgress() {
      const checked = steps.filter(step => step.checked).length;
      progress.value = checked;
      count.textContent = `${checked} / ${steps.length}`;
    }

    progress.max = steps.length;
    progress.parentElement.hidden = false;
    steps.forEach(step => {
      step.checked = initial.has(step.value);
      step.disabled = false;
      step.addEventListener('change', () => {
        const completed = new Set(steps.filter(item => item.checked).map(item => item.value));
        status.hidden = writeSet(key, completed);
        renderProgress();
      });
    });
    renderProgress();
  }

  const timer = document.getElementById('timer-display');
  if (timer) {
    const modes = [...document.querySelectorAll('[data-timer-minutes]')];
    const start = document.getElementById('timer-start');
    const reset = document.getElementById('timer-reset');
    const status = document.getElementById('timer-status');
    let duration = Number(modes[0].dataset.timerMinutes) * 60;
    let remaining = duration;
    let deadline = 0;
    let interval = 0;

    function display() {
      const parts = [Math.floor(remaining / 60), remaining % 60];
      timer.textContent = parts.map(part => String(part).padStart(2, '0')).join(':');
    }

    function stop() {
      clearInterval(interval);
      interval = 0;
      start.textContent = remaining > 0 && remaining < duration ? 'Жалғастыру' : 'Бастау';
    }

    function tick() {
      remaining = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
      display();
      if (remaining === 0) {
        stop();
        status.textContent = duration === 25 * 60 ? 'Оқу уақыты аяқталды. Үзіліс жаса.' : 'Үзіліс аяқталды.';
      }
    }

    function rewind() {
      remaining = duration;
      stop();
      display();
      status.textContent = '';
    }

    modes.forEach(mode => {
      mode.disabled = false;
      mode.addEventListener('click', () => {
        if (mode.getAttribute('aria-pressed') === 'true') return;
        modes.forEach(item => item.setAttribute('aria-pressed', String(item === mode)));
        duration = Number(mode.dataset.timerMinutes) * 60;
        rewind();
      });
    });
    start.disabled = false;
    reset.disabled = false;
    reset.addEventListener('click', rewind);
    start.addEventListener('click', () => {
      if (interval) {
        tick();
        if (!interval) return;
        stop();
        status.textContent = 'Таймер тоқтатылды.';
        return;
      }
      if (remaining === 0) rewind();
      deadline = Date.now() + (remaining * 1000);
      start.textContent = 'Кідірту';
      status.textContent = '';
      interval = setInterval(tick, 250);
    });
  }
})();
