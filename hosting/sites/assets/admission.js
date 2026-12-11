import {ADMISSION_KEY, formatDueDate, localToday, normalizeDueDate, orderTasks, readAdmissionTasks} from './path-progress.js';

(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const statistics = byId('admission-statistics');
  function openStatisticsLink() {
    if (statistics && location.hash === '#admission-statistics') statistics.open = true;
  }
  openStatisticsLink();
  window.addEventListener('hashchange', openStatisticsLink);
  const data = byId('admission-data').content;
  const schools = new Map([...data.querySelectorAll('[data-school]')].map(node => [node.dataset.school, node.dataset]));
  const topics = new Map([...data.querySelectorAll('[data-topic]')].map(node => [node.dataset.topic, node.dataset]));
  const checklist = byId('admission-tasks');
  const taskContent = checklist.querySelector('.admission-task-content');
  const taskList = checklist.querySelector('[data-admission-list]');
  const empty = checklist.querySelector('[data-admission-empty]');
  const progress = checklist.querySelector('[data-admission-progress]');
  const count = checklist.querySelector('[data-admission-count]');
  const storageStatus = checklist.querySelector('[data-admission-storage]');
  const calendarStatus = checklist.querySelector('[data-calendar-status]');
  const select = byId('admission-school');
  const add = byId('admission-add');
  const status = byId('admission-status');
  const buttons = [...document.querySelectorAll('[data-admission-topic]')];
  const params = new URLSearchParams(location.search);
  let topicKey = topics.has(params.get('topic')) ? params.get('topic') : topics.keys().next().value;
  let inMemory = readTasks();

  function readTasks() {
    return readAdmissionTasks().filter(item => schools.has(item.school) && topics.has(item.topic));
  }

  function updateTasks(change) {
    inMemory = change(storageStatus.hidden ? readTasks() : inMemory);
    try {
      localStorage.setItem(ADMISSION_KEY, JSON.stringify(inMemory));
      storageStatus.hidden = true;
    } catch {
      storageStatus.hidden = false;
    }
  }

  function selectedTask() {
    return inMemory.some(item => item.school === select.value && item.topic === topicKey);
  }

  function updateAddButton() {
    if (!add) return;
    const saved = selectedTask();
    add.setAttribute('aria-disabled', String(saved));
    add.textContent = saved ? 'Жоспарға қосылды' : 'Қадамды жоспарға қосу';
  }

  function renderTasks(focusedInput, preferredControl = 'check') {
    const completed = inMemory.filter(item => item.done).length;
    progress.max = Math.max(1, inMemory.length);
    progress.value = completed;
    count.value = completed + ' / ' + inMemory.length + ' қадам';
    taskContent.hidden = inMemory.length === 0;
    empty.hidden = inMemory.length > 0;
    taskList.replaceChildren();
    const ordered = orderTasks(inMemory);
    if (calendarStatus) {
      const nextDue = ordered.find(item => !item.done && item.due);
      const description = nextDue && (nextDue.due < localToday() ? 'Өтіп кеткен мерзім' : 'Ең жақын мерзім');
      calendarStatus.textContent = nextDue ? description + ': ' + formatDueDate(nextDue.due) + ' · ' + topics.get(nextDue.topic).action
        : 'Төмендегі қадамдарға өз мерзіміңді белгіле.';
    }
    for (const item of ordered) {
      const school = schools.get(item.school);
      const topic = topics.get(item.topic);
      const row = document.createElement('li');
      const label = document.createElement('label');
      const checkbox = document.createElement('input');
      checkbox.type = 'checkbox';
      checkbox.checked = item.done;
      const copy = document.createElement('span');
      const title = document.createElement('strong');
      const subtitle = document.createElement('small');
      title.textContent = topic.action;
      subtitle.textContent = school.name;
      copy.append(title, subtitle);
      label.append(checkbox, copy);
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.className = 'admission-remove';
      remove.textContent = '×';
      remove.setAttribute('aria-label', 'Қадамды өшіру: ' + topic.action + ' · ' + school.name);
      const matches = task => task.school === item.school && task.topic === item.topic;
      checkbox.addEventListener('change', () => {
        updateTasks(items => items.map(task => matches(task) ? {...task, done: checkbox.checked} : task));
        renderTasks(item);
      });
      remove.addEventListener('click', () => {
        updateTasks(items => items.filter(task => !matches(task)));
        renderTasks();
        (taskList.querySelector('input') || add || checklist.querySelector('a')).focus();
      });
      row.append(label, remove);
      let date;
      if (calendarStatus) {
        const dateLabel = document.createElement('label');
        dateLabel.className = 'plan-date';
        dateLabel.append('Мерзімі');
        date = document.createElement('input');
        date.type = 'date';
        date.value = item.due;
        date.min = '1000-01-01';
        date.max = '9999-12-31';
        date.setAttribute('aria-label', 'Мерзімі: ' + topic.action + ' · ' + school.name);
        date.addEventListener('change', () => {
          if (!date.validity.valid) return;
          const due = normalizeDueDate(date.value);
          const dateHadFocus = date === document.activeElement;
          updateTasks(items => items.map(task => matches(task) ? {...task, due} : task));
          renderTasks(dateHadFocus ? item : null, 'date');
        });
        dateLabel.append(date);
        row.insertBefore(dateLabel, remove);
      } else if (item.due) {
        const due = document.createElement('time');
        due.dateTime = item.due;
        due.textContent = formatDueDate(item.due);
        copy.append(due);
      }
      taskList.append(row);
      if (focusedInput && matches(focusedInput)) (preferredControl === 'date' && date ? date : checkbox).focus({preventScroll: true});
    }
    updateAddButton();
  }

  function renderAnswer() {
    const school = schools.get(select.value);
    const topic = topics.get(topicKey);
    const source = byId('admission-source');
    const housing = topicKey === 'dorm' && school.housing;
    byId('admission-question').textContent = topic.question;
    byId('admission-answer-school').textContent = school.name;
    byId('admission-answer-text').textContent = topic.text;
    byId('admission-school-link').href = school.page;
    byId('admission-guide').href = topic.guide;
    source.href = topic.source || housing || school.admission;
    source.textContent = topic.sourceLabel || (housing ? 'Жатақхананың ресми беті' : 'Ресми сайтты ашу');
    const chat = byId('admission-chat');
    const chatUrl = new URL(chat.href);
    chatUrl.searchParams.set('q', school.name + ' · ' + topic.question);
    chat.href = chatUrl;
    buttons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.admissionTopic === topicKey)));
    status.hidden = true;
    updateAddButton();
  }

  if (select) {
    if (schools.has(params.get('school'))) select.value = params.get('school');
    buttons.forEach(button => {
      button.disabled = false;
      button.addEventListener('click', () => {
        topicKey = button.dataset.admissionTopic;
        renderAnswer();
      });
    });
    add.addEventListener('click', () => {
      if (selectedTask()) return;
      const school = select.value;
      updateTasks(items => items.some(item => item.school === school && item.topic === topicKey) ? items
        : [...items, {school, topic: topicKey, done: false, due: ''}]);
      renderTasks();
      status.textContent = 'Қадам жоспарыңа қосылды.';
      status.hidden = false;
    });
    select.addEventListener('change', renderAnswer);
    select.disabled = false;
    add.hidden = false;
    renderAnswer();
  }

  window.addEventListener('storage', event => {
    if (event.key === ADMISSION_KEY || event.key === null) {
      inMemory = readTasks();
      renderTasks();
    }
  });
  renderTasks();
})();
