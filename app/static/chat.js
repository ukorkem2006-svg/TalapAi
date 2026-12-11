/* TALAP AI Chat: progressive enhancement, no external frontend libraries. */
(function () {
  'use strict';
  const root = document.getElementById('talap-chat');
  if (!root || !window.fetch) return;
  document.documentElement.classList.add('js-chat');
  const area = document.getElementById('chat-window');
  const list = document.getElementById('chat-messages');
  const welcome = document.getElementById('chat-welcome');
  const typing = document.getElementById('chat-typing');
  const input = document.getElementById('chat-question');
  const form = document.getElementById('chat-compose');
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content || '';
  const api = root.dataset.api;
  const feedbackApi = root.dataset.feedbackUrl;
  const clearButtons = [document.getElementById('new-chat'), document.getElementById('clear-chat')].filter(Boolean);
  const storageKey = 'talap-chat-v3';
  let history = [];
  let busy = false;

  function scrollBottom() { if (area) area.scrollTop = area.scrollHeight; }
  function save() {
    try { localStorage.setItem(storageKey, JSON.stringify(history.slice(-36))); }
    catch (_) { /* storage unavailable: chat stays usable */ }
  }
  function restore() {
    try {
      const parsed = JSON.parse(localStorage.getItem(storageKey) || '[]');
      if (Array.isArray(parsed)) history = parsed.filter(x => x && (x.role === 'user' || x.role === 'bot') && typeof x.text === 'string').slice(-36);
    } catch (_) { history = []; }
  }
  function elt(name, className, text) {
    const el = document.createElement(name);
    if (className) el.className = className;
    if (text !== undefined) el.textContent = text;
    return el;
  }
  function shortTime() {
    return new Intl.DateTimeFormat('kk-KZ', { hour: '2-digit', minute: '2-digit' }).format(new Date());
  }
  function showWelcome() { welcome.hidden = history.length > 0 || list.childElementCount > 0; }
  function appendMessage(message, shouldSave = true) {
    const isBot = message.role === 'bot';
    const row = elt('div', 'chat-msg-row ' + (isBot ? 'bot-row' : 'user-row'));
    if (isBot) row.appendChild(elt('span', 'chat-msg-avatar', '✦'));
    const stack = elt('div', 'msg-stack');
    const bubble = elt('div', 'bubble ' + (isBot ? 'bot answer-bubble' : 'user'));
    if (isBot && message.source) {
      const labels = { faq: '▣ Білім базасы', wikipedia: '◎ Wikipedia', web: '◎ Интернет', guide:'▤ TALAP Guide', university:'🎓 Университет', ai: '✦ Meta AI', chat: '✦ TALAP AI', none: 'ⓘ Ақпарат' };
      bubble.appendChild(elt('span', 'msg-badge', labels[message.source] || 'Жауап'));
    }
    bubble.appendChild(elt('div', 'msg-text', message.text));
    if (isBot && Array.isArray(message.sources) && message.sources.length) {
      const sources = elt('div', 'msg-sources');
      const guideUrls = new Set(Array.isArray(message.guide?.links) ? message.guide.links.map(link => link.url) : []);
      message.sources.forEach(item => {
        if (!item || typeof item.url !== 'string' || item.type === 'faq' || item.url.startsWith('/faq/') || guideUrls.has(item.url)) return;
        const local = /^\/(?![\/\\])/.test(item.url);
        if (!local && !item.url.startsWith('https://')) return;
        const a = elt('a', 'msg-source', '↗ ' + (item.title || item.publisher || 'Дереккөз'));
        a.href = item.url;
        a.title = item.title || item.url;
        if (!local) { a.target = '_blank'; a.rel = 'noopener noreferrer'; }
        sources.appendChild(a);
      });
      if (sources.childElementCount) bubble.appendChild(sources);
    }
    if (isBot && message.source !== 'faq' && message.guide) {
      const guide = message.guide;
      const card = elt('div', 'chat-guide-card');
      card.appendChild(elt('div', 'chat-guide-title', '▤ ' + guide.title));
      if (Array.isArray(guide.steps)) {
        const steps = elt('ol', 'chat-guide-steps');
        guide.steps.forEach(s => steps.appendChild(elt('li', '', s.title)));
        card.appendChild(steps);
      }
      const links = elt('div', 'chat-guide-actions');
      if (typeof guide.url === 'string' && /^\/(?![\/\\])/.test(guide.url)) {
        const details = elt('a', 'chat-guide-open', '↗ Толық нұсқаулық');
        details.href = guide.url; links.appendChild(details);
      }
      if (Array.isArray(guide.links)) guide.links.forEach(link => {
        if (!link.url || !link.url.startsWith('https://')) return;
        const official = elt('a', 'chat-guide-official', '↗ ' + link.title);
        official.href = link.url; official.target = '_blank'; official.rel = 'noopener noreferrer';
        links.appendChild(official);
      });
      if (guide.video && /^[\w-]{11}$/.test(guide.video.id)) {
        const video = elt('a', 'chat-guide-video', '▶ Видео нұсқаулық');
        video.href = 'https://www.youtube.com/watch?v=' + guide.video.id;
        video.target = '_blank'; video.rel = 'noopener noreferrer';
        links.appendChild(video);
      }
      card.appendChild(links); bubble.appendChild(card);
    }
    if (isBot && message.note) bubble.appendChild(elt('div', 'msg-note', message.note));
    if (isBot && Array.isArray(message.followUps) && message.followUps.length) {
      const related = elt('div', 'chat-follow-ups');
      related.setAttribute('aria-label', 'Осы тақырыптағы сұрақтар');
      message.followUps.filter(question => typeof question === 'string' && question.trim()).slice(0, 3).forEach(question => {
        const button = elt('button', '', question);
        button.type = 'button';
        button.addEventListener('click', () => send(question));
        related.appendChild(button);
      });
      bubble.appendChild(related);
    }
    stack.appendChild(bubble);
    const actions = elt('div', 'msg-actions');
    actions.appendChild(elt('span', '', message.time || shortTime()));
    if (isBot) {
      const copy = elt('button', '', '▢ Көшіру');
      copy.type = 'button';
      copy.title = 'Жауапты көшіру';
      copy.addEventListener('click', async () => {
        try { await navigator.clipboard.writeText(message.text); copy.textContent = '✓ Көшірілді'; }
        catch (_) { copy.textContent = 'Мәтінді таңдаңыз'; }
      });
      actions.appendChild(copy);
      if (message.question && !message.voted) {
        [-1, 1].reverse().forEach(rating => {
          const vote = elt('button', 'vote-btn', rating === 1 ? '👍' : '👎');
          vote.type = 'button';
          vote.title = rating === 1 ? 'Пайдалы жауап' : 'Жауап дұрыс емес';
          vote.setAttribute('aria-label', vote.title);
          vote.addEventListener('click', async () => {
            if (vote.disabled) return;
            const buttons = [...actions.querySelectorAll('.vote-btn')];
            buttons.forEach(b => b.disabled = true);
            try {
              const res = await fetch(feedbackApi, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
                body: JSON.stringify({ question: message.question, source: message.source || 'none', rating }) });
              if (!res.ok) throw Error('feedback');
              message.voted = true;
              buttons.forEach(b => b.remove());
              actions.appendChild(elt('span', '', '✓ Рақмет!'));
              save();
            } catch (_) { buttons.forEach(b => b.disabled = false); }
          });
          actions.appendChild(vote);
        });
      }
    }
    stack.appendChild(actions);
    row.appendChild(stack);
    list.appendChild(row);
    if (shouldSave) { history.push(message); save(); }
    showWelcome();
    scrollBottom();
  }
  async function send(question) {
    const q = (question || '').trim();
    if (!q || busy) return;
    if (q.length > 300) { input.setCustomValidity('300 таңбадан аспау керек'); input.reportValidity(); return; }
    input.setCustomValidity('');
    document.dispatchEvent(new Event('talap:chat-action'));
    const mode = document.querySelector('input[name="chat-mode"]:checked')?.value || 'auto';
    const context = history.slice(-8).map(m => ({ role: m.role, text: m.text }));
    appendMessage({ role: 'user', text: q, time: shortTime() });
    input.value = ''; input.style.height = '';
    input.setAttribute('aria-busy', 'true');
    busy = true;
    typing.hidden = false;
    clearButtons.forEach(button => { button.disabled = true; });
    form.querySelector('.send-button').disabled = true;
    scrollBottom();
    try {
      const res = await fetch(api, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf, 'Accept': 'application/json' },
        body: JSON.stringify({ question: q, mode, history: context }) });
      const data = await res.json();
      if (!res.ok) throw Error(data.error || 'Сұрау орындалмады. Қайта байқап көріңіз.');
      appendMessage({ role: 'bot', text: data.answer || '', source: data.source || 'none', sources: data.sources || [],
                      question: q, note: data.note || '', followUps: data.follow_ups || [], guide: data.guide || null, time: shortTime() });
    } catch (err) {
      appendMessage({ role: 'bot', text: err.message || 'Интернет байланысын тексеріңіз.', source: 'none', question: q, time: shortTime() });
    } finally {
      busy = false;
      typing.hidden = true;
      clearButtons.forEach(button => { button.disabled = false; });
      form.querySelector('.send-button').disabled = false;
      input.removeAttribute('aria-busy');
      input.focus({ preventScroll: true });
      scrollBottom();
    }
  }
  form.addEventListener('submit', e => { e.preventDefault(); send(input.value); });
  input.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(input.value); }
  });
  input.addEventListener('input', () => { input.style.height = 'auto'; input.style.height = Math.min(input.scrollHeight, 135) + 'px'; });
  root.querySelectorAll('[data-question]').forEach(b => b.addEventListener('click', () => send(b.dataset.question)));
  function clear() {
    document.dispatchEvent(new Event('talap:chat-action'));
    history = []; save(); list.replaceChildren(); welcome.hidden = false;
    input.focus();
  }
  clearButtons.forEach(button => button.addEventListener('click', clear));
  document.getElementById('export-chat')?.addEventListener('click', () => {
    const lines = history.map(m => `${m.role === 'user' ? 'Сұрақ' : 'TALAP AI'} (${m.time || ''}):\n${m.text}${m.sources?.length ? '\nДереккөздер:\n' + m.sources.map(s => s.url).join('\n') : ''}`).join('\n\n---\n\n');
    const blob = new Blob(['TALAP AI — чат тарихы\n\n' + lines], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob), a = document.createElement('a');
    a.href = url; a.download = 'TALAP-AI-chat.txt'; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  // If opened directly with a ?q= URL, retain the server-rendered answer.
  const incoming = new URLSearchParams(location.search).get('q');
  if (!incoming) {
    list.replaceChildren();
    restore();
    history.forEach(message => appendMessage(message, false));
  } else if (list.dataset.initialQuestion) {
    history = [{ role: 'user', text: list.dataset.initialQuestion }];
    if (list.dataset.initialAnswer) history.push({ role: 'bot', text: list.dataset.initialAnswer });
  }
  showWelcome();
  scrollBottom();
})();
