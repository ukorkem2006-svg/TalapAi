(() => {
  const form = document.getElementById('grant-quiz-form');
  if (!form) {
    document.getElementById('grant-result')?.focus({ preventScroll: true });
    return;
  }

  const tracker = form.querySelector('[data-grant-progress]');
  const progress = document.getElementById('grant-progress');
  const count = document.getElementById('grant-count');
  function updateProgress() {
    progress.value = form.querySelectorAll('input[type="radio"]:checked').length;
    count.value = `${progress.value} / ${progress.max}`;
  }
  form.addEventListener('change', updateProgress);
  window.addEventListener('pageshow', updateProgress);
  updateProgress();
  tracker.hidden = false;
})();
