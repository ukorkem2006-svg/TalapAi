import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { createContext, runInContext } from 'node:vm';

const script = name => readFileSync(new URL(`../app/static/${name}`, import.meta.url), 'utf8');

function element() {
  return Object.assign(new EventTarget(), {
    attributes: {},
    dataset: {},
    style: {},
    classList: { add() {} },
    value: '',
    textContent: '',
    setAttribute(name, value) { this.attributes[name] = value; },
    getAttribute(name) { return this.attributes[name]; },
    removeAttribute(name) { delete this.attributes[name]; },
    focus() { this.focused = true; },
    appendChild() {},
    replaceChildren() {},
    setCustomValidity() {},
    querySelectorAll() { return []; },
  });
}

function chatFixture({ language = 'ru', recognitionError, dictationEnabled = true } = {}) {
  const elements = Object.fromEntries([
    'site-language', 'site-theme', 'site-reading', 'reading-status', 'talap-chat',
    'chat-window', 'chat-messages', 'chat-welcome', 'chat-typing', 'chat-question',
    'chat-compose', 'new-chat',
  ].map(id => [id, element()]));
  const input = elements['chat-question'];
  const form = elements['chat-compose'];
  const quick = element();
  const requests = [];
  const fake = {};
  input.maxLength = 300;
  elements['talap-chat'].dataset.api = '/api/chat';
  elements['talap-chat'].querySelectorAll = () => [quick];
  quick.dataset.question = 'Быстрый вопрос';
  const submit = { before(button) { fake.button = button; } };
  form.querySelector = query => query === 'input,textarea' ? input : submit;
  form.after = status => { fake.status = status; };

  class Recognition {
    constructor() {
      if (recognitionError === 'constructor') throw new DOMException('', 'NotAllowedError');
      fake.recognition = this;
    }
    start() {}
    stop() { this.onend(); }
    abort() { this.aborted = true; this.onend(); }
  }

  const document = Object.assign(new EventTarget(), {
    currentScript: { hasAttribute: name => dictationEnabled && name === 'data-enable-dictation' },
    documentElement: element(),
    getElementById: id => elements[id] || null,
    createElement: element,
    querySelector: () => null,
    querySelectorAll: query => {
      if (query.includes('#chat-compose')) return [form];
      return query === '[data-dictate]' && fake.button ? [fake.button] : [];
    },
  });
  const fetch = async (_url, options) => {
    requests.push(JSON.parse(options.body));
    return { ok: true, json: async () => ({ answer: 'Готово' }) };
  };
  const window = Object.assign(new EventTarget(), { webkitSpeechRecognition: Recognition, fetch });
  const context = createContext({
    window, document, fetch, Event, DOMException, URLSearchParams,
    navigator: { platform: 'MacIntel' },
    location: { search: '' },
    matchMedia: () => ({ matches: false }),
    localStorage: {
      getItem: key => key === 'talap-language' ? language : null,
      setItem() {},
    },
  });

  runInContext(script('site-tools.js'), context);
  runInContext(script('chat.js'), context);

  return {
    fake, input, requests, quick, document, window,
    newChat: elements['new-chat'],
    start() {
      fake.button.dispatchEvent(new Event('click'));
      return fake.recognition;
    },
  };
}

test('keeps dictation off by default and allows typed messages', () => {
  const view = chatFixture({ dictationEnabled: false });
  assert.equal(view.fake.button, undefined);
  assert.equal(view.fake.status, undefined);
  view.quick.dispatchEvent(new Event('click'));
  assert.equal(view.requests[0].question, 'Быстрый вопрос');
});

test('dictates in the selected language and leaves the result as a draft', () => {
  for (const [language, locale] of [['ru', 'ru-RU'], ['kk', 'kk-KZ'], ['en', 'en-US']]) {
    const view = chatFixture({ language });
    const mic = view.start();
    assert.equal(mic.lang, locale);
    if (language === 'ru') {
      assert.equal(view.fake.status.textContent, 'Подключаю микрофон…');
      mic.onaudiostart();
      assert.equal(view.fake.status.textContent, 'Слушаю…');
    }
    mic.onresult({ resultIndex: 0, results: [[{ transcript: 'Проверка микрофона' }]] });
    mic.onend();
    assert.equal(view.input.value, 'Проверка микрофона');
    assert.equal(view.requests.length, 0);
    assert.equal(view.fake.button.getAttribute('aria-pressed'), 'false');
  }
});

test('Enter sends the existing draft, stops dictation, and ignores its late result', () => {
  const view = chatFixture();
  const mic = view.start();
  view.input.value = 'Готовый вопрос';
  view.input.dispatchEvent(Object.assign(new Event('keydown', { cancelable: true }), { key: 'Enter' }));
  assert.equal(view.requests[0].question, 'Готовый вопрос');
  assert.equal(mic.aborted, true);
  mic.onresult({ results: [[{ transcript: 'Запоздалый результат' }]] });
  assert.equal(view.input.value, '');
});

test('quick questions, new chat, and leaving the tab release the microphone', () => {
  for (const action of [
    view => view.quick.dispatchEvent(new Event('click')),
    view => view.newChat.dispatchEvent(new Event('click')),
    view => view.window.dispatchEvent(new Event('pagehide')),
    view => { view.document.hidden = true; view.document.dispatchEvent(new Event('visibilitychange')); },
  ]) {
    const view = chatFixture();
    const mic = view.start();
    action(view);
    assert.equal(mic.aborted, true);
    assert.equal(view.fake.button.getAttribute('aria-pressed'), 'false');
  }
});

test('denied permission restores focus and leaves a recoverable status', () => {
  const view = chatFixture();
  const mic = view.start();
  mic.onerror({ error: 'not-allowed' });
  assert.equal(view.fake.button.getAttribute('aria-pressed'), 'false');
  assert.match(view.fake.status.textContent, /доступ к микрофону/);
  assert.equal(view.input.focused, true);
  assert.equal(view.requests.length, 0);
});

test('handles browsers that throw while creating the recognition engine', () => {
  const view = chatFixture({ recognitionError: 'constructor' });
  view.start();
  assert.equal(view.fake.status.dataset.error, 'not-allowed');
  assert.equal(view.fake.button.getAttribute('aria-pressed'), 'false');
  assert.equal(view.input.focused, true);
});
