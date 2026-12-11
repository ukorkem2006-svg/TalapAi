import {ADMISSION_KEY, CAREER_KEY, formatDueDate, localToday, orderTasks, readAdmissionTasks, readCareerAnswers} from './path-progress.js';

const quiz = document.getElementById('home-career-action');
const nextStep = document.getElementById('home-next-step');
const link = nextStep.querySelector('a');
const description = nextStep.querySelector('p');
const originalQuizUrl = quiz.getAttribute('href');

function render() {
  const total = Number(quiz.dataset.total);
  const count = readCareerAnswers(total).length;
  const isInProgress = count > 0 && count < total;
  quiz.textContent = isInProgress ? 'Тестті жалғастыру' : count === total ? 'Тест нәтижесі' : 'Мамандық тесті';
  quiz.href = count ? originalQuizUrl + '?resume=1' : originalQuizUrl;
  const task = orderTasks(readAdmissionTasks()).find(item => !item.done);
  nextStep.hidden = !task && !isInProgress;
  link.hidden = isInProgress;
  if (isInProgress) {
    description.textContent = count + ' / ' + total + ' тапсырмаға жауап бердің.';
  } else if (task?.due) {
    const label = task.due < localToday() ? 'Өтіп кеткен мерзім: ' : 'Қабылдау жоспарындағы ең жақын мерзім: ';
    description.textContent = label + formatDueDate(task.due);
  } else {
    description.textContent = 'Қабылдау жоспарыңда орындалмаған қадам бар.';
  }
}

window.addEventListener('pageshow', render);
window.addEventListener('storage', event => {
  if ([null, ADMISSION_KEY, CAREER_KEY].includes(event.key)) render();
});
render();
