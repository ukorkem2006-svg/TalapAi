/* TALAP AI v5 · Interactive education portal chat and micro quest. */
(() => {
  const root = document.getElementById('home-chat');
  if (root && window.fetch) {
    const api = root.dataset.api;
    const form = document.getElementById('home-chat-form');
    const input = document.getElementById('home-chat-input');
    const thread = document.getElementById('home-chat-thread');
    const messages = document.getElementById('home-thread-messages');
    const loading = document.getElementById('home-chat-loading');
    const introduction = thread.querySelectorAll('.home-chat-greeting, .home-quick-queries');
    const expand = document.getElementById('expand-home-chat');
    const floating = document.getElementById('floating-chat');
    const floatingForm = document.getElementById('floating-chat-form');
    const floatingInput = document.getElementById('floating-chat-input');
    const floatingThread = document.getElementById('floating-chat-thread');
    const floatingMessages = document.getElementById('floating-chat-messages');
    const floatingLoading = document.getElementById('floating-chat-loading');
    const floatingExpand = document.getElementById('floating-chat-expand');
    const floatingMinimize = document.getElementById('floating-chat-minimize');
    const floatingLauncher = document.getElementById('floating-chat-launcher');
    const mobilePhone = window.matchMedia('(max-width: 620px)');
    if (floating && mobilePhone.matches) floating.classList.add('is-minimized');
    const token = document.querySelector('meta[name="csrf-token"]')?.content || '';
    const storageKey = 'talap-chat-v3';
    let history = [];
    let busy = false;
    try { const stored = JSON.parse(localStorage.getItem(storageKey) || '[]'); if (Array.isArray(stored)) history = stored.filter(x => x && ['user', 'bot'].includes(x.role) && typeof x.text === 'string').slice(-36); } catch (_) { /* unavailable */ }

    const make = (tag, className, text) => { const el = document.createElement(tag); el.className = className; if (text !== undefined) el.textContent = text; return el; };
    const makeLink = (url, title, kind = 'web') => {
      if (typeof url !== 'string' || !((url.startsWith('/') && !url.startsWith('//')) || /^https:\/\//.test(url))) return null;
      const a = make('a', 'home-source-link', (kind === 'egov' ? 'e' : '↗') + ' ' + title);
      a.href = url;
      if (url.startsWith('https://')) { a.target = '_blank'; a.rel = 'noopener noreferrer'; }
      return a;
    };
    function render(message) {
      introduction.forEach(section => { section.hidden = true; });
      const row = make('div', 'home-message ' + (message.role === 'user' ? 'from-user' : 'from-bot'));
      if (message.role === 'bot') {
        const avatar = make('span', 'mini-bot-avatar');
        avatar.setAttribute('aria-hidden', 'true');
        row.appendChild(avatar);
      }
      const contents = make('div', 'home-message-content');
      contents.appendChild(make('div', 'home-message-bubble', message.text));
      if (message.role === 'bot' && Array.isArray(message.sources)) {
        const guideLinks = Array.isArray(message.guide?.links) ? message.guide.links.map(link => link.url) : [];
        message.sources.filter(source => source && typeof source.url === 'string' && source.type !== 'faq' && !source.url.startsWith('/faq/')
          && !guideLinks.includes(source.url)).slice(0, 2).forEach(source => {
          const a = makeLink(source.url, source.title || source.publisher || 'Дереккөз');
          if (a) contents.appendChild(a);
        });
      }
      if (message.role === 'bot' && message.source !== 'faq' && message.guide) {
        const guide = message.guide;
        const card = make('div', 'home-guide-response');
        card.appendChild(make('b', '', '✦ ' + guide.title));
        if (Array.isArray(guide.links)) guide.links.slice(0, 2).forEach(link => { const a = makeLink(link.url, link.title, link.kind); if (a) card.appendChild(a); });
        const more = makeLink(guide.url, 'Толық қадамдар ↗');
        if (more) card.appendChild(more);
        contents.appendChild(card);
      }
      if (message.role === 'bot' && message.note) {
        contents.appendChild(make('div', 'msg-note', message.note));
      }
      if (message.role === 'bot' && Array.isArray(message.followUps) && message.followUps.length) {
        const related = make('div', 'chat-follow-ups');
        related.setAttribute('aria-label', 'Осы тақырыптағы сұрақтар');
        message.followUps.filter(question => typeof question === 'string' && question.trim()).slice(0, 3).forEach(question => {
          const button = make('button', '', question);
          button.type = 'button'; button.dataset.followUpQuestion = question;
          related.appendChild(button);
        });
        contents.appendChild(related);
      }
      row.appendChild(contents);
      messages.appendChild(row);
      if (floatingMessages) floatingMessages.appendChild(row.cloneNode(true));
      thread.scrollTop = thread.scrollHeight;
      if (floatingThread) floatingThread.scrollTop = floatingThread.scrollHeight;
    }
    const save = () => { try { localStorage.setItem(storageKey, JSON.stringify(history.slice(-36))); } catch (_) { /* private browsing */ } };
    // The landing chatbot starts with a friendly welcome; it shares history with the full chat.
    history.slice(-8).forEach(render);
    async function send(question, fromFloating = false) {
      const text = (question || '').trim();
      if (!text || busy || text.length > 300) return;
      document.dispatchEvent(new Event('talap:chat-action'));
      const context = history.slice(-8).map(({role, text: previous}) => ({role, text: previous}));
      const outgoing = {role: 'user', text};
      history.push(outgoing); render(outgoing); save();
      input.value = '';
      if (floatingInput) floatingInput.value = '';
      busy = true; loading.hidden = false; form.querySelector('button[type=submit]').disabled = true;
      if (floatingLoading) floatingLoading.hidden = false;
      if (floatingForm) floatingForm.querySelector('button[type=submit]').disabled = true;
      thread.scrollTop = thread.scrollHeight;
      try {
        const res = await fetch(api, {method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken': token,'Accept':'application/json'},body:JSON.stringify({question:text, mode:'auto', history:context})});
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'Жауап алу мүмкін болмады.');
        const reply = {role:'bot',text:data.answer || '',source:data.source || 'none',guide:data.guide || null,sources:data.sources || [],note:data.note || '',followUps:data.follow_ups || [],question:text};
        history.push(reply); render(reply); save();
      } catch (error) {
        const reply = {role:'bot',text:error.message || 'Желіге қосылу мүмкін болмады.'};
        history.push(reply); render(reply); save();
      } finally {
        busy = false; loading.hidden = true; form.querySelector('button[type=submit]').disabled = false;
        if (floatingLoading) floatingLoading.hidden = true;
        if (floatingForm) floatingForm.querySelector('button[type=submit]').disabled = false;
        const activeInput = fromFloating && floating?.classList.contains('is-visible') ? floatingInput : input;
        activeInput?.focus({preventScroll:true});
        thread.scrollTop = thread.scrollHeight;
        if (floatingThread) floatingThread.scrollTop = floatingThread.scrollHeight;
      }
    }
    form.addEventListener('submit', event => {event.preventDefault(); send(input.value);});
    floatingForm?.addEventListener('submit', event => {event.preventDefault(); send(floatingInput.value, true);});
    [messages, floatingMessages].filter(Boolean).forEach(container => {
      container.addEventListener('click', event => {
        const followUp = event.target.closest('[data-follow-up-question]');
        if (followUp) send(followUp.dataset.followUpQuestion, container === floatingMessages);
      });
    });
    root.querySelectorAll('[data-home-question]').forEach(button => button.addEventListener('click', () => send(button.dataset.homeQuestion)));
    function setExpanded(on) {
      root.classList.toggle('home-chat-expanded', on);
      document.body.classList.toggle('chat-expanded', on);
      expand.textContent = on ? '×' : '⤢';
      expand.setAttribute('title', on ? 'Кішірейту' : 'Толық экран');
      expand.setAttribute('aria-label', on ? 'Чатты кішірейту' : 'Чатты толық экранға кеңейту');
      syncFloatingVisibility();
      if (on) { input.focus({preventScroll:true}); thread.scrollTop = thread.scrollHeight; }
      else if (floating?.classList.contains('is-visible')) {
        const target = floating.classList.contains('is-minimized') ? floatingLauncher : floatingInput;
        target.focus({preventScroll:true});
      } else expand.focus({preventScroll:true});
    }
    // Do not display the phone before the main chat has actually been scrolled past.
    function syncFloatingVisibility() {
      if (!floating) return;
      const passedChat = root.getBoundingClientRect().bottom < Math.min(135, innerHeight * .26);
      const show = passedChat && !root.classList.contains('home-chat-expanded');
      floating.classList.toggle('is-visible', show);
      floating.inert = !show;
      floating.setAttribute('aria-hidden', String(!show));
      if (show) floatingThread.scrollTop = floatingThread.scrollHeight;
    }
    let scrollQueued = false;
    function onScrollOrResize() {
      if (scrollQueued) return;
      scrollQueued = true;
      requestAnimationFrame(() => { scrollQueued = false; syncFloatingVisibility(); });
    }
    window.addEventListener('scroll', onScrollOrResize, {passive:true});
    window.addEventListener('resize', onScrollOrResize, {passive:true});
    floatingExpand?.addEventListener('click', () => setExpanded(true));
    floatingMinimize?.addEventListener('click', () => {
      floating.classList.add('is-minimized');
      floatingLauncher?.focus({preventScroll:true});
    });
    floatingLauncher?.addEventListener('click', () => {
      floating.classList.remove('is-minimized');
      floatingInput?.focus({preventScroll:true});
    });
    // Double-click on phone frame (excluding actual controls) opens the original chat fullscreen.
    document.getElementById('floating-chat-shell')?.addEventListener('dblclick', event => {
      if (!event.target.closest('input,button,a,textarea')) setExpanded(true);
    });
    expand.addEventListener('click', () => setExpanded(!root.classList.contains('home-chat-expanded')));
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && root.classList.contains('home-chat-expanded')) setExpanded(false);
    });
    syncFloatingVisibility();
  }

  const quiz = document.getElementById('quest-board');
  if (quiz) {
    const questions = [
      {text:'Оқу таймерін бастамас бұрын не істеген пайдалы?',options:['Бір нақты тапсырма таңдау','Барлық пәнді қатар бастау','Хабарламаларды ашық қалдыру'],correct:0,explanation:'Оқу уақытын бір тапсырмаға арнап, кейін қысқа үзіліс жаса.'},
      {text:'Алғашқы портфолиоға нені қосуға болады?',options:['Тек дипломның көшірмесін','Өз жобаң мен ондағы үлесіңді','Басқа адамның жұмысын'],correct:1,explanation:'Шағын оқу жобасы жарайды. Мәселені, өз үлесіңді және нәтижені көрсет.'},
      {text:'Қабылдау мерзімін қайдан тексерген дұрыс?',options:['Досыңның болжамынан','Былтырғы стористен','Ресми қабылдау бетінен'],correct:2,explanation:'Қабылдау мерзімі өзгеруі мүмкін. Университеттің биылғы хабарландыруын қара.'}
    ];
    const count = document.getElementById('quest-count');
    const score = document.getElementById('quest-score');
    const meter = document.getElementById('quest-meter-fill');
    const title = document.getElementById('quest-question');
    const answers = document.getElementById('quest-answers');
    const feedback = document.getElementById('quest-feedback');
    const next = document.getElementById('quest-next');
    let step = 0, earned = 0, answered = false, completed = false;
    function render() {
      const q = questions[step];
      count.textContent = `${step + 1} / ${questions.length} СҰРАҚ`;
      meter.style.width = `${100 * step / questions.length}%`;
      title.textContent = q.text;
      feedback.textContent = '';
      next.hidden = true; answered = false;
      answers.replaceChildren();
      q.options.forEach((choice, i) => {
        const button = document.createElement('button');
        button.type = 'button'; button.textContent = choice;
        button.addEventListener('click', () => choose(i));
        answers.appendChild(button);
      });
    }
    function choose(option) {
      if (answered) return;
      answered = true;
      const q = questions[step];
      [...answers.children].forEach((button, i) => {button.disabled = true; button.classList.toggle('right', i === q.correct); button.classList.toggle('wrong', i === option && i !== q.correct);});
      if (option === q.correct) { earned++; score.textContent = String(earned); }
      feedback.textContent = (option === q.correct ? '✦ +1 жұлдыз! ' : '💡 Кішкентай кеңес: ') + q.explanation;
      next.hidden = false;
      next.textContent = step === questions.length - 1 ? 'Нәтижені көру' : 'Келесі сұрақ';
    }
    next.addEventListener('click', () => {
      if (completed) {step=0; earned=0; completed=false; score.textContent='0'; render(); return;}
      if (step < questions.length - 1) {step++; render(); return;}
      meter.style.width = '100%'; count.textContent = '✦ КВИЗ АЯҚТАЛДЫ';
      title.textContent = `Керемет! ${earned} / ${questions.length} жұлдыз жинадың!`;
      answers.replaceChildren();
      const link = document.createElement('a'); link.href=quiz.dataset.plannerUrl; link.className='quest-result-link'; link.textContent='Жеке жоспарды ашу'; answers.appendChild(link);
      feedback.textContent = '';
      next.textContent = 'Қайта ойнау ↻'; completed = true;
      for (let i=0; i<14; i++) {const star = document.createElement('span'); star.className='quest-confetti';star.textContent=i%2?'✧':'✦';star.style.setProperty('--x',`${(Math.random() - .5)*400}px`);star.style.setProperty('--y',`${-60-Math.random()*200}px`);quiz.appendChild(star);setTimeout(()=>star.remove(),1700);}
    });
    render();
  }

})();
