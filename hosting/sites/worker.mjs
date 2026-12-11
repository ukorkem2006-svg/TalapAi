const headers = {
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'same-origin',
  'Content-Security-Policy': "default-src 'self'; style-src 'self' https://fonts.googleapis.com; " +
    "font-src 'self' https://fonts.gstatic.com; frame-src https://www.youtube-nocookie.com; " +
    "form-action 'self'; base-uri 'none'; img-src 'self' data: https://korkyt.edu.kz " +
    'https://www.google.com https://upload.wikimedia.org https://commons.wikimedia.org https://*.gstatic.com',
};
const words = text => text.toLowerCase().match(/[\p{L}\p{N}_]+/gu) || [];
const clean = text => typeof text === 'string' ? text.trim().replace(/\s+/gu, ' ') : '';
const stopwords = new Set(SITE.stopwords);
const stem = word => word.slice(0, SITE.stem_length);
const stems = text => [...new Set(words(text).filter(word => word.length >= 2 && !stopwords.has(word)).map(stem))];
const faq = SITE.faq.map(item => ({...item,
  normalizedQuestion: words(item.question).join(' '),
  keywordStems: new Set(stems(item.keywords)), questionStems: new Set(stems(item.question)),
  answerStems: new Set(stems(item.answer)), suggestionWords: words(`${item.question} ${item.keywords}`),
}));

const escape = value => String(value).replace(/[&<>"']/g, char => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
})[char]);
const json = (data, status = 200) => Response.json(data, {status, headers: {...headers, 'Cache-Control': 'no-store'}});
const html = (data, status = 200) => new Response(data, {status, headers: {
  ...headers, 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store',
}});

function search(question) {
  const query = stems(question);
  if (!query.length) return [];
  const exactQuestion = words(question).join(' ');
  return faq.map(item => {
    const total = query.reduce((sum, token) => sum + (item.keywordStems.has(token) ? 1
      : item.questionStems.has(token) ? 0.8 : item.answerStems.has(token) ? 0.3 : 0), 0);
    const exact = item.normalizedQuestion === exactQuestion;
    return {...item, exact, score: exact ? 1 : total / query.length};
  }).filter(item => item.score >= SITE.min_score)
    .sort((a, b) => b.score - a.score || Number(b.exact) - Number(a.exact) || a.faq_id - b.faq_id).slice(0, 3);
}

function relatedFaq(best, history) {
  const turns = Array.isArray(history) ? history.slice(-8) : [];
  return faq.filter(item => item.category === best.category && item.faq_id !== best.faq_id && item.answer !== best.answer
    && !turns.some(turn => typeof turn?.text === 'string' && (turn.role === 'user'
      ? words(turn.text).join(' ') === item.normalizedQuestion : turn.text.includes(item.answer)))).slice(0, 3);
}

function suggest(text) {
  const input = clean(text).toLowerCase().slice(0, 100);
  if (!input) return SITE.popular;
  const allWords = words(input);
  const significant = allWords.filter(word => !stopwords.has(word));
  const query = significant.length ? significant : allWords;
  if (!query.length) return [];
  return faq.map(item => {
    const matched = query.filter(token => item.suggestionWords.some(word => word.startsWith(token) ||
      (token.length >= SITE.stem_length && word.startsWith(stem(token))))).length / query.length;
    const rank = item.question.toLowerCase().includes(input) ? 3 + matched : matched;
    return {...item, rank};
  }).filter(item => item.rank >= 0.5).sort((a, b) => b.rank - a.rank || a.faq_id - b.faq_id)
    .slice(0, 6).map(({faq_id, question, category, icon}) => ({faq_id, question, category, icon}));
}

function reply(question, mode, best = search(question)[0], history = []) {
  const text = question.toLowerCase();
  const message = words(text).join(' ');
  const terms = words(text);
  const school = mode === 'auto' ? SITE.schools.find(item => item.aliases.some(alias => alias.trim().length <= 5
    ? terms.includes(alias.trim()) : text.includes(alias))) : null;
  const guideMatch = mode === 'auto' && SITE.guide_terms.find(([, needles]) => needles.some(needle =>
    needle === 'ент' || needle === 'убт' ? terms.includes(needle) : text.includes(needle)));
  const guide = guideMatch ? SITE.guides[guideMatch[0]] : null;
  let body = {question, source: 'none', answer: 'Білім базасынан жауап табылмады. Сұрақты басқаша жазыңыз.',
    provider: 'Білім базасы', sources: [], status: 'ok', note: '', follow_ups: [], guide: guide?.card || null};
  if (Object.hasOwn(SITE.smalltalk, message)) {
    return {...body, source: 'chat', answer: SITE.smalltalk[message], provider: 'TALAP AI'};
  }
  if (Object.hasOwn(SITE.grant_alternatives, message)) {
    const link = SITE.guides.apply.card.links[0];
    return {...body, source: 'guide', answer: SITE.grant_alternatives[message], provider: 'TALAP AI', guide: null,
      sources: [{...link, publisher: 'eGov', type: 'web'}]};
  }
  if (SITE.elaboration.includes(message)) {
    const previous = Array.isArray(history) ? history.slice(-8).reverse().find(turn =>
      turn?.role === 'user' && typeof turn.text === 'string' && !SITE.elaboration.includes(words(turn.text).join(' '))) : null;
    const prior = previous ? search(previous.text.slice(0, SITE.max_question))[0] : null;
    const related = prior?.score >= 0.7 ? relatedFaq(prior, history) : [];
    return related.length ? {...body, source: 'faq', answer: `${related[0].question}\n\n${related[0].answer}`,
      follow_ups: related.slice(1).map(item => item.question)} : {...body, answer: 'Қай бөлігін нақтылайық? Тақырыпты немесе оқу бағдарламасын жазыңыз.'};
  }
  if (school) {
    const sources = [{title: 'Ресми қабылдау ақпараты', url: school.admission, publisher: school.short, type: 'web'},
      {title: 'Университет картасы', url: `/universities/${school.slug}`, publisher: 'TALAP AI', type: 'university'}];
    if (guide) {
      const russian = !/[әғқңөұүһі]/u.test(text) && terms.some(word =>
        ['как', 'какие', 'какой', 'сколько', 'где', 'когда', 'документы', 'поступить', 'общежитие'].includes(word));
      const answer = russian ? `${guide.russian_title} — ${school.short}\n\n${guide.russian_steps}\n\n` +
        'Актуальные требования уточните по ссылке университета под ответом.' : `${school.name}\n\n${guide.answer}`;
      return {...body, source: 'guide', answer, sources, provider: 'TALAP AI · Нұсқаулық'};
    }
    return {...body, source: 'university', answer: school.answer, sources, provider: 'TALAP AI · Университет деректері'};
  }
  if (guide && (!best || best.score < 0.7)) {
    return {...body, source: 'guide', answer: guide.answer, provider: 'TALAP AI · Нұсқаулық',
      sources: guide.card.links.map(link => ({...link, publisher: link.kind === 'egov' ? 'eGov' : 'ҰТО', type: 'web'}))};
  }
  if (best && (mode === 'local' || best.score >= 0.7)) {
    body = {...body, source: 'faq', answer: best.answer,
      follow_ups: relatedFaq(best, history).map(item => item.question)};
  }
  return body;
}

function canUseMeta(request, env) {
  const email = request.headers.get('oai-authenticated-user-email');
  return Boolean(env.META_API_KEY && env.META_OWNER_EMAIL &&
    request.headers.get('oai-authenticated-user-id') && email &&
    email.trim().toLowerCase() === env.META_OWNER_EMAIL.trim().toLowerCase());
}

async function metaAnswer(env, question, matches, history) {
  const conversation = Array.isArray(history) ? history.slice(-8).flatMap(item => {
    if (!item || !['user', 'bot'].includes(item.role) || typeof item.text !== 'string') return [];
    const text = item.text.trim().slice(0, 700);
    return text ? [{role: item.role, text}] : [];
  }) : [];
  const model = env.META_MODEL || SITE.meta.model;
  const unavailable = 'Meta Model API уақытша қолжетімсіз.';
  let timeout;
  let stage = 'request';
  try {
    const request = new Request('https://api.meta.ai/v1/responses', {
      method: 'POST', redirect: 'manual',
      headers: {'Authorization': `Bearer ${env.META_API_KEY}`, 'Content-Type': 'application/json'},
      body: JSON.stringify({model, instructions: SITE.meta.instructions, store: false,
        max_output_tokens: 1000, reasoning: {effort: 'low'}, input: JSON.stringify({question,
          faq: matches.map(item => ({question: item.question, answer: item.answer})), conversation})}),
    });
    stage = 'fetch';
    const response = await Promise.race([fetch(request), new Promise((_, reject) => {
      timeout = setTimeout(() => reject(new Error('Meta request timeout')), 20000);
    })]);
    if (!response.ok) {
      console.warn('Meta upstream HTTP status', response.status);
      return {error: SITE.meta.errors[response.status] || `${unavailable} (HTTP ${response.status})`};
    }
    stage = 'response';
    const data = await response.json();
    const answer = (typeof data?.output_text === 'string' ? data.output_text :
      (Array.isArray(data?.output) ? data.output : []).filter(item => item?.type === 'message')
        .flatMap(item => Array.isArray(item.content) ? item.content : [])
        .filter(part => part?.type === 'output_text' && typeof part.text === 'string')
        .map(part => part.text).join('\n\n')).trim();
    return answer ? {answer, model} : {error: 'Meta AI жауап мәтінін қайтармады.'};
  } catch (error) {
    const description = stage === 'response' ? 'Unreadable upstream JSON' : String(error?.message || '')
      .replaceAll(env.META_API_KEY, '[secret]').replaceAll(env.META_OWNER_EMAIL, '[owner]').slice(0, 170);
    console.warn('Meta request failed', stage, error?.name || 'Error', description);
    return {error: unavailable};
  } finally {
    clearTimeout(timeout);
  }
}

async function chatReply(request, env, question, payload) {
  const mode = payload.mode || 'auto';
  if (!['auto', 'local', 'ai'].includes(mode)) return json({error: 'Белгісіз іздеу режимі.'}, 400);
  const allowed = canUseMeta(request, env) && request.headers.get('sec-fetch-site') !== 'cross-site';
  if (mode === 'ai' && !allowed) return json({error: 'Meta AI үшін сайт иесінің ChatGPT аккаунтымен кіріңіз.'}, 403);

  const matches = search(question);
  const basic = reply(question, mode, matches[0], payload.history);
  if (mode !== 'ai' && SITE.elaboration.includes(words(question).join(' '))) return json(basic);
  if (mode !== 'ai' && !(mode === 'auto' && allowed && basic.source === 'none')) return json(basic);

  const result = await metaAnswer(env, question, matches.filter(match => match.score >= 0.7), payload.history);
  if (result.error) {
    if (mode === 'ai') return json({error: result.error}, 502);
    const note = 'Meta AI уақытша жауап бермеді. Білім базасы тексерілді.';
    return json({...basic, note});
  }
  return json({...basic, source: 'ai', provider: `Meta AI · ${result.model}`, answer: result.answer, sources: [], follow_ups: []});
}

function chatPage(request, env, url) {
  const allowed = canUseMeta(request, env);
  const login = env.META_API_KEY && env.META_OWNER_EMAIL && !request.headers.has('oai-authenticated-user-id');
  const provider = allowed ? 'Meta AI қосылды' : login
    ? 'Білім базасы · <a href="/signin-with-chatgpt?return_to=%2Fchat" target="_top">Meta AI үшін ChatGPT-мен кіру</a>'
    : 'Білім базасы · Онлайн нұсқа';
  const option = allowed ? '<label><input type="radio" name="chat-mode" value="ai"><span>✧ Meta AI</span></label>' : '';
  const question = clean(url.searchParams.get('q')).slice(0, SITE.max_question);
  const answer = question ? reply(question, 'auto') : null;
  const links = answer?.sources.map(source => `<a class="home-source-link" href="${escape(source.url)}">${escape(source.title)}</a>`).join('') || '';
  const turn = answer ? `<div class="bubble user">${escape(question)}</div>
    <div class="bubble bot answer-bubble"><div class="msg-text">${escape(answer.answer)}</div>${links}</div>` : '';
  return html(SITE.pages['/chat'].replace('<!-- TALAP_CHAT_PROVIDER -->', provider)
    .replace('<!-- TALAP_META_OPTION -->', option).replace('<!-- TALAP_DIRECT_CHAT -->', () => turn)
    .replace('data-initial-question=""', () => `data-initial-question="${escape(question)}"`)
    .replace('data-initial-answer=""', () => `data-initial-answer="${escape(answer?.answer || '')}"`));
}

async function gradeGrantQuiz(request) {
  const page = SITE.pages['/admission/grant-quiz'];
  let form;
  try { form = await request.formData(); }
  catch { return html(page, 400); }
  const questions = SITE.grant_quiz;
  const selections = questions.map((question, i) => {
    const input = form.getAll(`question-${i + 1}`);
    return input.length === 1 ? question.options.findIndex((_, j) => input[0] === String(j)) : -1;
  });
  if (selections.some(index => index < 0)) {
    return html(page.replace('<form method="post"', '<p class="grant-error" role="alert">Барлық сұраққа бір жауаптан таңда.</p><form method="post"'), 422);
  }
  const score = questions.filter((question, i) => question.correct === selections[i]).length;
  const answers = questions.map((question, i) => {
    const correct = question.correct === selections[i];
    return `<article class="grant-card" data-quiz-correct="${correct}"><span class="grant-answer-status">${correct ? 'Дұрыс' : 'Қайталап көр'}</span>
      <h3>${i + 1}. ${escape(question.prompt)}</h3><p><b>Жауабың:</b> ${escape(question.options[selections[i]])}</p>
      ${correct ? '' : `<p><b>Дұрыс жауап:</b> ${escape(question.options[question.correct])}</p>`}
      <p>${escape(question.explanation)}</p><a href="/guides/${escape(question.guide)}">Нұсқаулықты оқу</a></article>`;
  }).join('');
  const result = `<section class="grant-result" id="grant-result" tabindex="-1" aria-labelledby="grant-result-title">
    <h2 id="grant-result-title">Нәтиже: ${score} / ${questions.length}</h2></section><div class="grant-review">${answers}</div>
    <div class="portal-actions grant-result-actions"><a class="portal-button portal-button-primary" href="/admission/grant-quiz">Қайта тапсыру</a>
    <a class="portal-button portal-button-soft" href="/planner">Жоспарымды ашу</a></div>`;
  return html(page.replace(/<form method="post"[^>]*id="grant-quiz-form"[^>]*>[\s\S]*?<\/form>/u, () => result));
}

function searchPage(raw) {
  const question = clean(raw);
  let results;
  if (question.length > SITE.max_question) {
    results = `<p class="alert error">Сұрақ ${SITE.max_question} таңбадан аспауы керек.</p>`;
  } else if (!question) {
    results = '<p class="muted">Танымал сұрақтар</p><ul class="faq-list">' + SITE.popular.map(item =>
      `<li><a href="/faq/${item.faq_id}">${escape(item.question)}</a></li>`).join('') + '</ul>';
  } else {
    const found = search(question);
    results = found.length ? `<p class="muted">Табылған жауаптар: ${found.length}</p>` + found.map(item => `
      <article class="card result"><div class="result-meta"><span class="tag">${escape(item.category)}</span>
      <span class="score">${Math.round(item.score * 100)}%</span></div>
      <h2><a href="/faq/${item.faq_id}">${escape(item.question)}</a></h2><p>${escape(item.answer)}</p></article>`).join('')
      : '<div class="card empty"><h2>Жауап табылмады</h2><p>Сұрақты басқаша жазыңыз немесе <a href="/categories">санаттарды қараңыз</a>.</p></div>';
  }
  return html(SITE.pages['/search'].replace('TALAP_SEARCH_QUERY', () => escape(question.slice(0, SITE.max_question)))
    .replace('<!-- TALAP_RESULTS -->', () => results));
}

function comparison(searchParams) {
  const selected = [...new Set(searchParams.getAll('university'))].sort();
  const path = '/universities/compare';
  const query = new URLSearchParams(selected.map(slug => ['university', slug]));
  if (!selected.length && searchParams.get('pick')) query.set('pick', searchParams.get('pick'));
  const route = query.size ? `${path}?${query}` : path;
  if (Object.hasOwn(SITE.pages, route)) return html(SITE.pages[route]);
  return selected.length ? html(SITE.pages.compare_error, 400) : html(SITE.pages[path]);
}

export default {
  async fetch(request, env = {}) {
    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, '') || '/';
    if (path === '/admission/grant-quiz' && request.method === 'POST') return gradeGrantQuiz(request);
    if (path === '/api/chat' || path === '/api/feedback') {
      if (request.method !== 'POST') return json({error: 'Сұраныс әдісі дұрыс емес.'}, 405);
      let payload;
      try {
        const content = await request.text();
        if (content.length > 16384) return json({error: 'Сұраныс тым ұзын.'}, 413);
        payload = JSON.parse(content);
      } catch {
        return json({error: 'Сұраныс пішімі дұрыс емес.'}, 400);
      }
      const question = clean(payload?.question);
      if (!question || question.length > SITE.max_question) return json({error: `Сұрақ 1–${SITE.max_question} таңба болуы керек.`}, 400);
      if (path === '/api/chat') return chatReply(request, env, question, payload);
      return [-1, 1].includes(payload.rating) ? json({saved: true, storage: 'browser'}) : json({error: 'Қате баға.'}, 400);
    }
    if (request.method !== 'GET' && request.method !== 'HEAD') return html(SITE.pages['404'], 405);
    if (path === '/api/suggest') return json({suggestions: suggest(url.searchParams.get('q'))});
    if (path === '/search') return searchPage(url.searchParams.get('q'));
    if (path === '/universities/compare') return comparison(url.searchParams);
    if (path === '/chat') return chatPage(request, env, url);
    if (path === '/guides/study-abroad' && url.searchParams.get('lang') === 'ru') return html(SITE.pages[`${path}?lang=ru`]);
    if (Object.hasOwn(ASSETS, path)) {
      const asset = ASSETS[path];
      return new Response(Uint8Array.from(atob(asset.data), c => c.charCodeAt(0)), {headers: {
        ...headers, 'Content-Type': asset.type, 'Cache-Control': url.searchParams.has('v')
          ? 'public, max-age=31536000, immutable' : 'no-cache',
      }});
    }
    return Object.hasOwn(SITE.pages, path) && path.startsWith('/') ? html(SITE.pages[path]) : html(SITE.pages['404'], 404);
  },
};
