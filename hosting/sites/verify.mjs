import test from 'node:test';
import assert from 'node:assert/strict';
import worker from './dist/server/index.js';

const get = path => worker.fetch(new Request(`https://talap.example${path}`));
const chat = question => worker.fetch(new Request('https://talap.example/api/chat', {
  method: 'POST', body: JSON.stringify({question, mode: 'auto'}),
}));

test('portal pages and assets open without local server', async () => {
  for (const path of ['/', '/careers', '/admission', '/admission/grant-quiz', '/planner', '/play', '/chat', '/guides',
    '/guides/study-abroad', '/guides/study-abroad?lang=ru', '/universities', '/categories/1', '/faq/1']) {
    const response = await get(path);
    assert.equal(response.status, 200, path);
    assert.doesNotMatch(await response.text(), /href="\/admin\/|127\.0\.0\.1|localhost:\d+/);
  }
  assert.match((await get('/static/portal.css')).headers.get('content-type'), /text\/css/);
  assert.match((await get('/static/pathway.css')).headers.get('content-type'), /text\/css/);
  assert.equal((await get('/static/orientation.js')).status, 200);
  assert.equal((await get('/static/admission.js')).status, 200);
  assert.match((await get('/static/lucide/award.svg')).headers.get('content-type'), /image\/svg/);
  assert.match((await get('/static/career-media/teacher.jpg')).headers.get('content-type'), /image\/jpeg/);
  assert.match(await (await get('/admission')).text(), /id="admission-statistics"/);
  assert.match(await (await get('/careers')).text(), /youtube-nocookie\.com\/embed\//);
  assert.equal((await get('/admin')).status, 404);
});

test('guides render existing cards and the international route', async () => {
  const guides = await (await get('/guides')).text();
  assert.equal([...guides.matchAll(/class="guide-tile tone-/g)].length, 7);
  assert.match(guides, /href="\/guides\/study-abroad"/);
  assert.match(guides, /style\.css\?v=[0-9a-f]{12}/);
  const css = await (await get('/static/style.css')).text();
  assert.doesNotMatch(css, /\.reveal\s*\{[^}]*opacity\s*:\s*0\b/);
});

test('chat gives category-specific steps and an official link', async () => {
  const response = await chat('Как поступить в университет Коркыт Ата?');
  const answer = await response.json();
  assert.equal(answer.source, 'guide');
  assert.match(answer.answer, /Подайте заявление/);
  assert.match(answer.sources[0].url, /^https:\/\/korkyt\.edu\.kz\//);
  assert.equal((await chat('')).status, 400);
});

test('FAQ answers and follow-ups stay in the hosted chat', async () => {
  const question = 'Қабылдау үшін қандай құжаттар қажет?';
  const first = await (await chat(question)).json();
  assert.equal(first.source, 'faq');
  assert.deepEqual(first.sources, []);
  assert.ok(first.follow_ups.length > 0);
  const detail = await worker.fetch(new Request('https://talap.example/api/chat', {
    method: 'POST', body: JSON.stringify({question: 'Толығырақ', history: [{role: 'user', text: question}]}),
  }));
  assert.equal((await detail.json()).source, 'faq');
});

test('the hosted grant quiz shows the same scoring and review', async () => {
  const route = 'https://talap.example/admission/grant-quiz';
  const body = new URLSearchParams({'question-1': '1', 'question-2': '0', 'question-3': '2', 'question-4': '1', 'question-5': '0'});
  const graded = await worker.fetch(new Request(route, {method: 'POST', body}));
  assert.equal(graded.status, 200);
  assert.match(await graded.text(), /5 \/ 5/);
  const incomplete = await worker.fetch(new Request(route, {method: 'POST', body: new URLSearchParams({'question-1': '0'})}));
  assert.equal(incomplete.status, 422);
});

test('FAQ and autocomplete return results', async () => {
  const response = await get('/search?q=' + encodeURIComponent('Қандай құжаттар қажет?'));
  const text = await response.text();
  assert.match(text, /Табылған жауаптар/);
  assert.match(text, /href="\/faq\//);
  assert.doesNotMatch(text, /TALAP_SEARCH_QUERY|TALAP_RESULTS/);
  const data = await (await get('/api/suggest?q=' + encodeURIComponent('құжат'))).json();
  assert.ok(data.suggestions.length > 0);
});

test('university comparison works in any order', async () => {
  const compare = await get('/universities/compare?university=nu&university=aitu');
  assert.equal(compare.status, 200);
  assert.match(await compare.text(), /Салыстыру нәтижесі/);
  assert.equal((await get('/universities/compare?university=unknown&university=nu')).status, 400);
});

test('only the authenticated owner can use the hosted Meta key', async t => {
  const env = {META_API_KEY: 'example-test-only', META_OWNER_EMAIL: 'owner@example.test'};
  const owner = {'oai-authenticated-user-id': 'abc', 'oai-authenticated-user-email': 'owner@example.test'};
  const other = {...owner, 'oai-authenticated-user-email': 'guest@example.test'};
  const route = 'https://talap.example/chat';
  assert.match(await (await worker.fetch(new Request(route), env)).text(), /signin-with-chatgpt/);
  const signedIn = await (await worker.fetch(new Request(route, {headers: owner}), env)).text();
  assert.match(signedIn, /name="chat-mode" value="ai"/);
  assert.doesNotMatch(signedIn, /owner@example\.test|example-test-only/);

  const upstream = t.mock.method(globalThis, 'fetch', async request => {
    assert.equal(request.url, 'https://api.meta.ai/v1/responses');
    assert.equal(request.headers.get('Authorization'), 'Bearer example-test-only');
    const body = await request.json();
    assert.equal(body.store, false);
    assert.equal(JSON.parse(body.input).question, 'Объясни фотосинтез');
    return Response.json({output: [{type: 'message', content: [{type: 'output_text', text: 'Ответ Meta'}]}]});
  });
  const ask = (headers, mode = 'ai') => worker.fetch(new Request('https://talap.example/api/chat', {
    method: 'POST', headers, body: JSON.stringify({question: 'Объясни фотосинтез', mode}),
  }), env);
  assert.equal((await ask({})).status, 403);
  assert.equal((await ask(other)).status, 403);
  assert.equal((await ask({...owner, 'sec-fetch-site': 'cross-site'})).status, 403);
  assert.equal(upstream.mock.callCount(), 0);
  const reply = await (await ask(owner)).json();
  assert.equal(reply.source, 'ai');
  assert.equal(reply.answer, 'Ответ Meta');
  assert.equal(upstream.mock.callCount(), 1);
});
