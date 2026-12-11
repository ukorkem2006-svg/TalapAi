(() => {
  const select = document.getElementById('site-language');
  const themeButton = document.getElementById('site-theme');
  if (!select || !themeButton) return;

  const copy = {
    kk: {
      settings: 'Сайт баптаулары', read: 'Дыбыстап оқу мәзірі', readPage: 'Бетті оқу', readReply: 'Соңғы жауапты оқу',
      stop: 'Тоқтату', dark: 'Қараңғы режим', light: 'Жарық режим', language: 'Интерфейс тілі',
      skip: 'Негізгі мазмұнға өту', menu: 'Мәзір', chat: 'AI-чат', careers: 'Мамандықтар', universities: 'Университеттер',
      admissions: 'Қабылдау', guides: 'Нұсқаулықтар', plan: 'Жоспарым', knowledge: 'Білім базасы', categories: 'Санаттар',
      sections: 'Бөлімдер', abroad: 'Шетелде оқу', certificate: 'ҰБТ сертификатын ҰТО-дан тексеру',
      statistics: 'Қабылдау статистикасы',
      chatSubtitle: 'Қабылдау және білім базасы', greeting: 'Сәлем! Сұрағың бар ма?', greetingHint: 'Тақырыпты таңда немесе өз сұрағыңды жаз.',
      headingLead: 'Талапкерлерге арналған', headingBot: 'чатбот', intro: 'Құжаттар, гранттар және университеттер туралы сұра. Жауапты чаттан ал және қосымша сұрақ қой.',
      knowledgeHint: 'Тақырыпты өзің ізде немесе чатта сұра.', message: 'Сұрағыңызды жазыңыз…', loading: 'Жауап ізделуде…',
      fullChat: 'Толық чат', careerPrompt: 'Мамандық', documents: 'Құжаттар', dorm: 'Жатақхана',
      search: 'Іздеу', question: 'Сұрағыңыз', searchPrompt: 'Мысалы: қандай құжаттар қажет?',
      chatHeader: 'AI көмекші', assistantReady: 'Көмекші дайын', saveChat: 'Сақтау', clearChat: 'Тазалау',
      answerSource: 'Жауап көзі:', autoMode: 'Ақылды іздеу', webMode: 'Интернет', send: 'Жіберу', enterHint: 'Enter — жіберу · Shift + Enter — жаңа жол',
      askCareer: 'Мамандықты қалай таңдауға болады?', askDocs: 'Қорқыт Ата университетіне қандай құжаттар керек?',
      askDorm: 'Жатақханаға қалай орналасамын?', askAbroad: 'Қазақстаннан шетелдік университетке қалай түсемін?',
      planB: 'Грант ала алмадым', askPlanB: 'Грант ала алмасам не істеймін?',
      dictate: 'Дауыспен енгізу', stopMic: 'Диктовканы тоқтату', starting: 'Микрофон қосылып жатыр…', listening: 'Тыңдап тұрмын…',
      micHelp: 'Браузер дыбысты тану қызметіне жіберуі мүмкін. Мәтін жіберер алдында өңделеді.',
      micUnavailable: 'Бұл браузерде диктовка қолжетімсіз. Сұрақты пернетақтамен жазыңыз.',
      micError: 'Диктовканы іске қосу мүмкін болмады.',
      micPermission: 'Браузер микрофонға рұқсат бермеді. Сайт пен жүйе рұқсаттарын тексеріңіз.',
      micService: 'Браузердің дауыс тану қызметі қолжетімсіз.',
      micDevice: 'Микрофонға қосылу мүмкін болмады. Жүйедегі дыбыс енгізуді тексеріңіз.',
      micLanguage: 'Браузер бұл тілді танымайды. Мәзірден РУС немесе ENG таңдап көріңіз.',
      micSilence: 'Дауыс естілмеді. Батырманы қайта басып, сөйлеп көріңіз.',
      micStopped: 'Диктовка тоқтатылды.',
      macDictation: 'Mac жүйесінде сұрақ өрісінде пернетақтадағы микрофон пернесін немесе «Өңдеу → Диктовканы бастау» пәрменін қолданыңыз.',
      ready: 'Мәтінді тексеріп, жіберіңіз.', noVoice: 'Бұл тілге арналған дауыс құрылғыда табылмады.',
      reading: 'Дыбыстап оқылып жатыр.', noText: 'Оқитын жауап әлі жоқ.', speechUnavailable: 'Бұл браузерде дыбыстап оқу қолжетімсіз.',
    },
    ru: {
      settings: 'Настройки сайта', read: 'Меню озвучивания', readPage: 'Прочитать страницу', readReply: 'Прочитать последний ответ',
      stop: 'Остановить', dark: 'Тёмная тема', light: 'Светлая тема', language: 'Язык интерфейса',
      skip: 'К основному содержанию', menu: 'Меню', chat: 'AI-чат', careers: 'Профессии', universities: 'Университеты',
      admissions: 'Поступление', guides: 'Инструкции', plan: 'Мой план', knowledge: 'База знаний', categories: 'Категории',
      sections: 'Разделы', abroad: 'Учёба за рубежом', certificate: 'Проверить сертификат ЕНТ на сайте НЦТ',
      statistics: 'Статистика поступления',
      chatSubtitle: 'Поступление и база знаний', greeting: 'Привет! Есть вопрос?', greetingHint: 'Выбери тему или напиши свой вопрос.',
      headingLead: 'Чатбот для', headingBot: 'абитуриентов', intro: 'Спроси о документах, грантах и университетах. Получи ответ в чате и уточни детали.',
      knowledgeHint: 'Найди тему самостоятельно или спроси в чате.', message: 'Напишите вопрос…', loading: 'Ищу ответ…',
      fullChat: 'Полный чат', careerPrompt: 'Профессия', documents: 'Документы', dorm: 'Общежитие',
      search: 'Поиск', question: 'Ваш вопрос', searchPrompt: 'Например: какие документы нужны?',
      chatHeader: 'AI-помощник', assistantReady: 'Помощник готов', saveChat: 'Сохранить', clearChat: 'Очистить',
      answerSource: 'Источник ответа:', autoMode: 'Умный поиск', webMode: 'Интернет', send: 'Отправить', enterHint: 'Enter — отправить · Shift + Enter — новая строка',
      askCareer: 'Как выбрать специальность?', askDocs: 'Какие документы нужны для поступления в университет Коркыт Ата?',
      askDorm: 'Как получить место в общежитии?', askAbroad: 'Как поступить в зарубежный университет из Казахстана?',
      planB: 'Не получил грант', askPlanB: 'Что делать, если не получил грант?',
      dictate: 'Диктовать вопрос', stopMic: 'Остановить диктовку', starting: 'Подключаю микрофон…', listening: 'Слушаю…',
      micHelp: 'Браузер может передать аудио сервису распознавания. Текст можно проверить перед отправкой.',
      micUnavailable: 'Диктовка в этом браузере недоступна. Введите вопрос с клавиатуры.',
      micError: 'Не удалось запустить диктовку.',
      micPermission: 'Браузер не разрешил доступ к микрофону. Проверьте разрешение для сайта и браузера.',
      micService: 'Сервис распознавания речи в браузере недоступен.',
      micDevice: 'Не удалось подключиться к микрофону. Проверьте устройство ввода в настройках системы.',
      micLanguage: 'Браузер не распознаёт выбранный язык. Смените язык в меню сайта и попробуйте снова.',
      micSilence: 'Речь не слышна. Нажмите на микрофон и попробуйте ещё раз.',
      micStopped: 'Диктовка остановлена.',
      macDictation: 'На Mac можно использовать клавишу микрофона или меню «Правка → Начать диктовку» в поле вопроса.',
      ready: 'Проверьте текст и отправьте сообщение.', noVoice: 'На устройстве не найден голос для этого языка.',
      reading: 'Читаю вслух.', noText: 'Ответа для чтения пока нет.', speechUnavailable: 'Озвучивание в этом браузере недоступно.',
    },
    en: {
      settings: 'Site settings', read: 'Read aloud menu', readPage: 'Read the page', readReply: 'Read the latest answer', stop: 'Stop',
      dark: 'Dark theme', light: 'Light theme', language: 'Interface language', skip: 'Skip to main content', menu: 'Menu',
      chat: 'AI chat', careers: 'Careers', universities: 'Universities', admissions: 'Admissions', guides: 'Guides',
      plan: 'My plan', knowledge: 'Knowledge base', categories: 'Categories', sections: 'Sections', abroad: 'Study abroad',
      certificate: 'Verify your UNT certificate on the NTC website', chatSubtitle: 'Admissions and knowledge base',
      statistics: 'Admissions statistics',
      greeting: 'Hi! Have a question?', greetingHint: 'Choose a topic or enter your question.', headingLead: 'Chatbot for', headingBot: 'applicants',
      intro: 'Ask about documents, grants and universities. Get an answer in the chat and ask a follow-up question.',
      knowledgeHint: 'Look up a topic or ask in the chat.', message: 'Type your question…', loading: 'Looking for an answer…',
      fullChat: 'Full chat', careerPrompt: 'Careers', documents: 'Documents', dorm: 'Housing', askCareer: 'How do I choose a degree?',
      search: 'Search', question: 'Your question', searchPrompt: 'For example: what documents do I need?',
      chatHeader: 'AI assistant', assistantReady: 'Assistant ready', saveChat: 'Save chat', clearChat: 'Clear chat',
      answerSource: 'Answer source:', autoMode: 'Smart search', webMode: 'Web', send: 'Send', enterHint: 'Enter to send · Shift + Enter for a new line',
      askDocs: 'What documents do I need to apply to Korkyt Ata University?', askDorm: 'How do I apply for student housing?',
      askAbroad: 'How do I apply to a university abroad from Kazakhstan?', planB: 'No grant?', askPlanB: 'What can I do if I did not receive a grant?',
      dictate: 'Dictate a question', stopMic: 'Stop dictation', starting: 'Connecting to the microphone…', listening: 'Listening…',
      micHelp: 'Your browser may send audio to a speech service. Review the transcript before sending.',
      micUnavailable: 'Dictation is unavailable in this browser. You can still type your question.',
      micError: 'Dictation could not start.',
      micPermission: 'The browser denied microphone access. Check the site and system permissions.',
      micService: 'The browser speech recognition service is unavailable.',
      micDevice: 'The browser could not connect to the microphone. Check your system input device.',
      micLanguage: 'This browser cannot recognize the selected language. Change the site language and try again.',
      micSilence: 'No speech was detected. Click the microphone and try again.',
      micStopped: 'Dictation stopped.',
      macDictation: 'On Mac, use the microphone key or Edit → Start Dictation in the question field.',
      ready: 'Check the text and send your message.', noVoice: 'A voice for this language is unavailable on this device.',
      reading: 'Reading aloud.', noText: 'There is no answer to read yet.', speechUnavailable: 'Reading aloud is unavailable in this browser.',
    },
  };
  const locale = { kk: 'kk-KZ', ru: 'ru-RU', en: 'en-US' };
  function stored(key) { try { return localStorage.getItem(key); } catch { return null; } }
  function save(key, value) { try { localStorage.setItem(key, value); } catch { /* session-only */ } }
  let language = Object.hasOwn(copy, stored('talap-language')) ? stored('talap-language') : 'kk';
  let dark = (stored('talap-theme') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')) === 'dark';
  const t = key => copy[language][key];
  function label(node, text) { node.setAttribute('aria-label', text); node.title = text; }
  function applyTheme() {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    themeButton.textContent = dark ? '☀' : '☾';
    themeButton.setAttribute('aria-pressed', String(dark));
    themeButton.setAttribute('aria-label', t('dark'));
    themeButton.title = t(dark ? 'light' : 'dark');
  }
  function applyLanguage() {
    select.value = language;
    document.documentElement.dataset.uiLanguage = language;
    document.querySelectorAll('[data-ui]').forEach(node => {
      const text = t(node.dataset.ui);
      if (text) { node.textContent = text; node.lang = language; }
    });
    document.querySelectorAll('[data-ui-label]').forEach(node => {
      const text = t(node.dataset.uiLabel);
      if (text) label(node, text);
    });
    document.querySelectorAll('[data-ui-placeholder]').forEach(node => { node.placeholder = t(node.dataset.uiPlaceholder); });
    document.querySelectorAll('[data-ui-question]').forEach(node => { node.dataset.homeQuestion = t(node.dataset.uiQuestion); });
    document.querySelectorAll('[data-dictate]').forEach(button => {
      if (button.getAttribute('aria-pressed') === 'true') label(button, t('stopMic'));
      else label(button, `${t('dictate')}. ${t('micHelp')}`);
    });
    applyTheme();
  }
  themeButton.addEventListener('click', () => { dark = !dark; save('talap-theme', dark ? 'dark' : 'light'); applyTheme(); });
  select.addEventListener('change', () => { language = select.value; save('talap-language', language); applyLanguage(); });

  const synth = window.speechSynthesis;
  const readingStatus = document.getElementById('reading-status');
  const readingMenu = document.getElementById('site-reading');
  let readingRun = 0;
  readingMenu.addEventListener('keydown', event => {
    if (event.key === 'Escape' && readingMenu.open) {
      event.stopPropagation();
      readingMenu.open = false;
      readingMenu.querySelector('summary').focus();
    }
  });
  function textLanguage(text) {
    if (/[әғқңөұүһі]/i.test(text)) return 'kk';
    if (/[а-яё]/i.test(text)) return 'ru';
    return /[a-z]/i.test(text) ? 'en' : language;
  }
  function speak(nodes) {
    if (!synth || !window.SpeechSynthesisUtterance) { readingStatus.textContent = t('speechUnavailable'); return; }
    const run = ++readingRun;
    synth.cancel();
    let missingVoice = false;
    const voices = synth.getVoices();
    const queue = nodes.flatMap(node => {
      const text = node.innerText?.trim();
      if (!text) return [];
      const code = node.getAttribute('lang') || textLanguage(text);
      const voice = voices.find(item => item.lang.toLowerCase().startsWith(code.toLowerCase()));
      if (!voice && (voices.length || code === 'kk')) { missingVoice = true; return []; }
      const chunks = text.match(/.{1,210}(?:\s|$)|.{1,210}/gs) || [];
      return chunks.map(chunk => ({chunk, code, voice}));
    });
    if (!queue.length) { readingStatus.textContent = t(missingVoice ? 'noVoice' : 'noText'); return; }
    readingStatus.textContent = t('reading');
    function nextChunk() {
      if (run !== readingRun) return;
      const item = queue.shift();
      if (!item) { readingStatus.textContent = missingVoice ? t('noVoice') : ''; return; }
      const utterance = new SpeechSynthesisUtterance(item.chunk);
      utterance.lang = locale[item.code] || item.code;
      if (item.voice) utterance.voice = item.voice;
      utterance.onend = nextChunk;
      utterance.onerror = () => { if (run === readingRun) readingStatus.textContent = t('noVoice'); };
      synth.speak(utterance);
    }
    nextChunk();
  }
  document.querySelectorAll('[data-read]').forEach(button => button.addEventListener('click', () => {
    if (button.dataset.read === 'stop') { ++readingRun; synth?.cancel(); readingStatus.textContent = ''; return; }
    if (button.dataset.read === 'reply') {
      const replies = [...document.querySelectorAll('#home-thread-messages .from-bot .home-message-bubble, #chat-messages .bot-row .msg-text, #chat-messages > .bubble.bot')];
      speak(replies.slice(-1));
    } else {
      const readable = 'h1,h2,h3,h4,p,li,caption,th,td,dt,dd,.msg-text,.home-message-bubble';
      const blocks = [...document.querySelectorAll(`main :is(${readable})`)];
      speak(blocks.filter(node => node.getClientRects().length && !node.parentElement.closest(readable)));
    }
  }));

  if (!document.currentScript?.hasAttribute('data-enable-dictation')) {
    applyLanguage();
    return;
  }

  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const mac = /^Mac/i.test(navigator.userAgentData?.platform || navigator.platform || '');
  const micErrors = {
    'not-allowed': 'micPermission',
    'service-not-allowed': 'micService',
    'audio-capture': 'micDevice',
    'language-not-supported': 'micLanguage',
    'no-speech': 'micSilence',
    network: 'micService',
    aborted: 'micStopped',
  };
  let currentDictation;
  document.addEventListener('talap:chat-action', () => currentDictation?.cancel());
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) currentDictation?.cancel();
  });
  window.addEventListener('pagehide', () => currentDictation?.cancel());

  for (const form of document.querySelectorAll('#home-chat-form,#floating-chat-form,#chat-compose')) {
    const input = form.querySelector('input,textarea');
    const submit = form.querySelector('button[type="submit"]');
    if (!input || !submit) continue;

    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'dictate-button';
    button.dataset.dictate = '';
    button.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10v1a7 7 0 0 0 14 0v-1M12 18v4M8 22h8"/></svg>';
    button.setAttribute('aria-pressed', 'false');
    const status = document.createElement('p');
    status.className = 'dictation-status';
    status.setAttribute('role', 'status');
    submit.before(button);
    form.after(status);

    function showStatus(key, error = '') {
      status.textContent = t(key);
      if (error) status.dataset.error = error;
      else delete status.dataset.error;
      if (mac && error && !['no-speech', 'aborted'].includes(error)) {
        status.textContent += ` ${t('macDictation')}`;
      }
    }

    function resetMic() {
      button.setAttribute('aria-pressed', 'false');
      label(button, `${t('dictate')}. ${t('micHelp')}`);
    }

    function showStartError(error) {
      const code = error.name === 'NotAllowedError' || error.name === 'SecurityError'
        ? 'not-allowed' : 'start-failed';
      showStatus(micErrors[code] || 'micError', code);
      input.focus();
    }

    button.addEventListener('click', () => {
      if (!Recognition) {
        showStatus('micUnavailable', 'unsupported');
        input.focus();
        return;
      }
      if (currentDictation?.button === button) {
        currentDictation.recognition.stop();
        return;
      }

      currentDictation?.cancel();
      let recognition;
      try {
        recognition = new Recognition();
        recognition.lang = locale[language];
        recognition.interimResults = false;
        recognition.continuous = false;
      } catch (error) {
        showStartError(error);
        return;
      }
      const session = {
        recognition,
        button,
        cancel() {
          currentDictation = null;
          resetMic();
          status.textContent = '';
          recognition.abort();
        },
      };
      currentDictation = session;
      button.setAttribute('aria-pressed', 'true');
      label(button, t('stopMic'));
      showStatus('starting');

      recognition.onaudiostart = () => {
        if (currentDictation === session) showStatus('listening');
      };
      recognition.onresult = event => {
        if (currentDictation !== session) return;
        const phrase = event.results[event.resultIndex ?? 0]?.[0]?.transcript?.trim();
        if (!phrase) {
          showStatus('micSilence', 'no-speech');
          return;
        }
        const joined = [input.value.trim(), phrase].filter(Boolean).join(' ');
        input.value = input.maxLength > 0 ? joined.slice(0, input.maxLength) : joined;
        input.dispatchEvent(new Event('input', { bubbles: true }));
        input.focus();
        showStatus('ready');
      };
      recognition.onnomatch = () => {
        if (currentDictation === session) showStatus('micSilence', 'no-speech');
      };
      recognition.onerror = event => {
        if (currentDictation !== session) return;
        currentDictation = null;
        resetMic();
        showStatus(micErrors[event.error] || 'micError', event.error || 'unknown');
        input.focus();
      };
      recognition.onend = () => {
        if (currentDictation !== session) return;
        currentDictation = null;
        resetMic();
        if ([t('starting'), t('listening')].includes(status.textContent)) showStatus('micStopped');
      };
      try {
        recognition.start();
      } catch (error) {
        currentDictation = null;
        resetMic();
        showStartError(error);
      }
    });

    form.addEventListener('submit', () => {
      if (currentDictation?.button === button) currentDictation.cancel();
      status.textContent = '';
      delete status.dataset.error;
    });
  }
  select.addEventListener('change', () => currentDictation?.cancel(), { capture: true });
  applyLanguage();
})();
