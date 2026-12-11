export const CAREER_KEY = 'talap-career-answers-v1';
export const ADMISSION_KEY = 'talap-admission-tasks-v1';

function readArray(key) {
  try {
    const value = JSON.parse(localStorage.getItem(key));
    return Array.isArray(value) ? value : [];
  } catch {
    return [];
  }
}

export function readCareerAnswers(total) {
  const answers = readArray(CAREER_KEY);
  return answers.length <= total &&
    answers.every(value => Number.isInteger(value) && value >= 1 && value <= 5) ? answers : [];
}

export function normalizeDueDate(value) {
  if (typeof value !== 'string' || !/^[1-9][0-9]{3}-[0-9]{2}-[0-9]{2}$/.test(value)) return '';
  const date = new Date(value + 'T00:00:00Z');
  return Number.isFinite(+date) && date.toISOString().slice(0, 10) === value ? value : '';
}

export function readAdmissionTasks() {
  const unique = new Map();
  for (const item of readArray(ADMISSION_KEY)) {
    if (typeof item?.school !== 'string' || typeof item.topic !== 'string' || typeof item.done !== 'boolean') continue;
    unique.set(JSON.stringify([item.school, item.topic]), {...item, due: normalizeDueDate(item.due)});
  }
  return [...unique.values()];
}

export function orderTasks(tasks) {
  return [...tasks].sort((a, b) =>
    Number(a.done) - Number(b.done) ||
    (a.due || '9999-99-99').localeCompare(b.due || '9999-99-99'));
}

export function formatDueDate(value) {
  const months = ['қаңтар', 'ақпан', 'наурыз', 'сәуір', 'мамыр', 'маусым',
    'шілде', 'тамыз', 'қыркүйек', 'қазан', 'қараша', 'желтоқсан'];
  const [year, month, day] = value.split('-').map(Number);
  return year + ' жылғы ' + day + ' ' + months[month - 1];
}

export function localToday() {
  const today = new Date();
  return [today.getFullYear(), today.getMonth() + 1, today.getDate()].map(n => String(n).padStart(2, '0')).join('-');
}
