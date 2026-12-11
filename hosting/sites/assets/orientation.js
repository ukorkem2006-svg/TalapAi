import {CAREER_KEY, readCareerAnswers} from './path-progress.js';
import {scoreInterests} from './orientation-scores.js';

(() => {
  'use strict';
  const module = document.getElementById('orientation');
  const activities = JSON.parse(module.dataset.activities);
  const form = document.getElementById('orientation-form');
  const start = document.getElementById('orientation-start');
  const question = document.getElementById('orientation-question');
  const count = document.getElementById('orientation-count');
  const chapterDescription = document.getElementById('orientation-chapter-description');
  const chapters = [...form.querySelectorAll('[data-chapter]')];
  const progress = document.getElementById('orientation-progress');
  const back = document.getElementById('orientation-back');
  const next = document.getElementById('orientation-next');
  const returnToResult = document.getElementById('orientation-return');
  const result = document.getElementById('orientation-result');
  const summary = document.getElementById('orientation-summary');
  const scores = document.getElementById('orientation-scores');
  const scoreRows = new Map([...scores.querySelectorAll('[data-score]')].map(row => [row.dataset.score, row]));
  const cards = [...document.querySelectorAll('[data-direction]')];
  const matches = document.getElementById('orientation-matches');
  const recommendations = [...matches.querySelectorAll('[data-recommendation]')];
  const options = [...form.querySelectorAll('input[name="interest"]')];
  const storageStatus = document.getElementById('orientation-storage');
  const numberFormat = new Intl.NumberFormat('kk-KZ', {maximumFractionDigits: 2});
  let answers = readCareerAnswers(activities.length);
  let step = Math.min(answers.length, activities.length - 1);

  function updateStartLabel() {
    start.textContent = answers.length === activities.length ? 'Нәтижені ашу'
      : answers.length ? 'Тестті жалғастыру' : 'Тестті бастау';
  }

  function save() {
    try {
      localStorage.setItem(CAREER_KEY, JSON.stringify(answers));
      storageStatus.textContent = '';
    } catch {
      storageStatus.textContent = 'Жауаптарды осы браузерде сақтау мүмкін болмады.';
    }
    updateStartLabel();
  }

  function showQuestion() {
    module.hidden = false;
    result.hidden = true;
    form.hidden = false;
    const [, activity] = activities[step];
    question.textContent = activity;
    count.textContent = (step + 1) + ' / ' + activities.length + ' тапсырма';
    for (const option of options) option.checked = Number(option.value) === answers[step];
    back.disabled = step === 0;
    next.textContent = step === activities.length - 1 ? 'Нәтижені көру' : 'Келесі →';
    updateProgress();
    question.focus({preventScroll: true});
    module.scrollIntoView({block: 'start', behavior: 'instant'});
  }

  function updateProgress() {
    const current = chapters.findLast(button => Number(button.dataset.start) <= step);
    chapterDescription.textContent = current.dataset.description;
    progress.value = answers.length;
    for (const [index, button] of chapters.entries()) {
      const end = index + 1 < chapters.length ? Number(chapters[index + 1].dataset.start) : activities.length;
      button.disabled = Number(button.dataset.start) > answers.length;
      button.toggleAttribute('data-complete', end <= answers.length);
      if (button === current) button.setAttribute('aria-current', 'step');
      else button.removeAttribute('aria-current');
    }
    next.disabled = answers[step] === undefined;
    returnToResult.hidden = answers.length !== activities.length || step === activities.length - 1;
  }

  function showResult(focus = true) {
    const {ordered, leads, balanced} = scoreInterests(activities, answers);
    const strongest = new Set(leads);
    const results = new Map(ordered.map(item => [item.key, item]));
    for (const {key, score} of ordered) {
      const row = scoreRows.get(key);
      row.querySelector('meter').value = score;
      row.querySelector('[data-score-value]').textContent = numberFormat.format(score) + ' / 5';
      row.toggleAttribute('data-lead', strongest.has(key));
      scores.append(row);
    }
    for (const card of cards) {
      const match = strongest.has(card.dataset.direction);
      card.classList.toggle('career-card-match', match);
      card.querySelector('.career-match').hidden = !match;
    }
    matches.hidden = strongest.size === 0;
    const names = [];
    for (const recommendation of recommendations) {
      const key = recommendation.dataset.recommendation;
      const match = strongest.has(key);
      recommendation.hidden = !match;
      if (match) {
        const {example, rating} = results.get(key);
        recommendation.querySelector('[data-interest-reason]').textContent = `«${example}» тапсырмасына ${rating} / 5 бердің.`;
        names.push(recommendation.querySelector('h3').textContent);
      }
    }
    if (names.length === 1) summary.textContent = `Ең жоғары баға жинаған бағыт — ${names[0]}.`;
    else if (names.length > 1) summary.textContent = 'Бірнеше бағыт бірдей жоғары баға жинады. Әр бағыттың шағын тапсырмасын байқап көр.';
    else if (balanced) summary.textContent = 'Алты бағыттың бағасы бірдей. Байқап көргің келетін бағытты төменнен таңда.';
    else summary.textContent = 'Барлық бағыттың орташа бағасы 3 немесе одан төмен. Қай іс ұнайтынын білу үшін шағын тапсырмаларды байқап көр.';
    if (focus) {
      module.hidden = false;
      form.hidden = true;
      result.hidden = false;
      document.getElementById('orientation-result-title').focus({preventScroll: true});
      module.scrollIntoView({block: 'start', behavior: 'instant'});
    }
  }

  start.addEventListener('click', () => {
    if (answers.length === activities.length) showResult();
    else {
      step = answers.length;
      showQuestion();
    }
  });
  form.addEventListener('change', event => {
    if (!event.target.matches('input[name="interest"]')) return;
    answers[step] = Number(event.target.value);
    save();
    updateProgress();
    if (answers.length === activities.length) showResult(false);
  });
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (step === activities.length - 1) showResult();
    else {
      step += 1;
      showQuestion();
    }
  });
  for (const chapter of chapters) chapter.addEventListener('click', () => {
    step = Number(chapter.dataset.start);
    showQuestion();
  });
  back.addEventListener('click', () => {
    step -= 1;
    showQuestion();
  });
  returnToResult.addEventListener('click', () => showResult());
  document.getElementById('orientation-review').addEventListener('click', () => {
    step = 0;
    showQuestion();
  });
  document.getElementById('orientation-restart').addEventListener('click', () => {
    answers = [];
    step = 0;
    cards.forEach(card => {
      card.classList.remove('career-card-match');
      card.querySelector('.career-match').hidden = true;
    });
    save();
    showQuestion();
  });
  updateStartLabel();
  if (answers.length === activities.length) showResult(false);
  start.hidden = false;
  if (new URLSearchParams(location.search).get('resume') === '1' && answers.length) start.click();

  function openTrial() {
    const trial = document.getElementById(location.hash.slice(1));
    if (trial?.matches('details.career-trial')) {
      trial.open = true;
      trial.querySelector('summary').focus({preventScroll: true});
    }
  }
  for (const link of matches.querySelectorAll('a[href^="#trial-"]')) link.addEventListener('click', () => {
    const trial = document.getElementById(link.hash.slice(1));
    trial.open = true;
    trial.querySelector('summary').focus({preventScroll: true});
  });
  window.addEventListener('hashchange', openTrial);
  openTrial();
  for (const exercise of document.querySelectorAll('[data-career-trial]')) {
    const feedback = exercise.querySelector('.trial-feedback');
    exercise.addEventListener('change', () => { feedback.hidden = true; });
    exercise.addEventListener('submit', event => {
      event.preventDefault();
      const selected = exercise.querySelector('input:checked');
      if (!selected) return;
      feedback.textContent = selected.dataset.feedback;
      feedback.hidden = false;
    });
  }
})();
