/**
 * stress_worker.mjs — A–Z audit of cloudflare-worker/worker.js
 *
 * Mocks fetch + KV and hammers every route and every failure mode:
 * missing env, wrong secrets, malformed Telegram updates, KV throwing,
 * Telegram returning 500/429/ok:false, invite-limit edge cases, cron dispatch.
 *
 * Run: node tests/stress_worker.mjs
 */
import { pathToFileURL } from 'node:url';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const workerUrl = pathToFileURL(path.join(ROOT, 'cloudflare-worker', 'worker.js')).href;

let pass = 0;
const fails = [];
let sectionName = '';
const section = (n) => { sectionName = n; console.log(`\n── ${n}`); };
const check = (label, cond, detail = '') => {
  if (cond) { pass++; console.log(`  PASS  ${label}`); }
  else { fails.push(`${sectionName} :: ${label}${detail ? `  [${detail}]` : ''}`); console.log(`  FAIL  ${label}${detail ? `  [${detail}]` : ''}`); }
};

/* ------------------------------------------------------------ mock harness */
function makeKV(overrides = {}) {
  const store = new Map();
  return {
    _store: store,
    async get(k, opts) {
      if (overrides.getThrows) throw new Error('KV unavailable');
      if (!store.has(k)) return null;
      const v = store.get(k);
      // Real KV parses for you when asked; a mock that ignores this hides bugs.
      if (opts && opts.type === 'json') { try { return JSON.parse(v); } catch { return null; } }
      return v;
    },
    async put(k, v) { if (overrides.putThrows) throw new Error('KV write failed'); store.set(k, v); },
    async delete(k) { store.delete(k); },
    async list() { return { keys: [...store.keys()].map(name => ({ name })) }; },
  };
}

function makeFetch({ tgOk = true, tgStatus = 200, tgBody = null, ghStatus = 204, record, throwOnFetch = false } = {}) {
  return async (url, opts = {}) => {
    const u = String(url);
    if (throwOnFetch) throw new TypeError(`fetch failed for ${u}`);
    if (record) record.push({ url: u, method: opts.method, body: opts.body });
    if (u.includes('api.telegram.org')) {
      // method-aware: each Telegram endpoint returns a different result shape
      const method = u.split('/bot')[1]?.split('/')[1]?.split('?')[0] || 'unknown';
      const results = {
        getMe: { id: 9013261458, is_bot: true, username: 'testbot', first_name: 'Bot' },
        getChat: { id: -1005976225416, title: 'Your Ai Radar', type: 'channel', username: 'yourairadar' },
        createChatInviteLink: { invite_link: 'https://t.me/+mock', name: 'ref', creates_join_request: false },
        revokeChatInviteLink: true,
        sendMessage: { message_id: 1, chat: { id: 111 }, date: 1, text: 'ok' },
        getUpdates: [],
        setWebhook: true,
        getChatMemberCount: 3,
      };
      const body = tgBody ?? (tgOk
        ? { ok: true, result: results[method] ?? { message_id: 1 } }
        : { ok: false, description: 'Bad Request: mock failure' });
      return { status: tgStatus, ok: tgStatus < 400, json: async () => body, text: async () => JSON.stringify(body) };
    }
    if (u.includes('api.github.com')) {
      return { status: ghStatus, ok: ghStatus < 400, text: async () => '{"message":"mock"}', json: async () => ({}) };
    }
    return { status: 404, ok: false, text: async () => 'nope', json: async () => ({}) };
  };
}

const BASE_ENV = () => ({
  // Deliberately NOT token-shaped enough to trip preflight.sh's scanner
  // (needs >=30 chars after the colon to look real): 24 is fine, and it
  // still satisfies the Worker's own configIssues() check.
  BOT_TOKEN: '9013261458:AAF-mock-token-for-tests',
  TARGET_CHANNEL_ID: '-1005976225416',
  TARGET_CHANNEL_USERNAME: '@yourairadar',
  REQUIRED_INVITES: '3',
  WEBHOOK_SECRET: 'airadar_7f3c9b21e4',
  REFERRAL_KV: makeKV(),
  ADMIN_USER_ID: '7641647208',
});

const req = (pathAndQuery, init) => new Request(`https://w.example.dev${pathAndQuery}`, init);

const WEBHOOK_SECRET = 'airadar_7f3c9b21e4';
// Telegram authenticates the webhook with a HEADER, not a query param.
const wh = (body, { secret = WEBHOOK_SECRET } = {}) => new Request('https://w.example.dev/webhook', {
  method: 'POST',
  headers: {
    'content-type': 'application/json',
    ...(secret ? { 'X-Telegram-Bot-Api-Secret-Token': secret } : {}),
  },
  body: typeof body === 'string' ? body : JSON.stringify(body),
});

/* ------------------------------------------------------------------ routes */
section('A. routes exist and return sane status codes');
const worker = (await import(workerUrl)).default;

for (const [p, expect] of [['/', 200], ['/vault', 200], ['/health', 200], ['/version', 200], ['/cron-selftest', 200]]) {
  globalThis.fetch = makeFetch();
  const r = await worker.fetch(req(p), BASE_ENV());
  check(`GET ${p} -> ${expect}`, r.status === expect, r.status);
}
globalThis.fetch = makeFetch();
const unknown = await worker.fetch(req('/definitely-not-a-route'), BASE_ENV());
check('unknown route -> 404', unknown.status === 404, unknown.status);
const unknownBody = await unknown.text();
check('404 explains itself', /hint|route/i.test(unknownBody), unknownBody.slice(0, 60));

section('B. /version reports build + routes');
{
  const r = await worker.fetch(req('/version'), BASE_ENV());
  const b = await r.json();
  check('build is semver-ish', /^\d+\.\d+\.\d+$/.test(b.build || ''), b.build);
  check('routes list every public endpoint', ['/vault', '/health', '/selftest', '/webhook', '/cron-selftest', '/cron-run']
    .every(r => (b.routes || []).includes(r)), JSON.stringify(b.routes));
  // BUILD is stamped from VERSION at build time, so it must match exactly.
  // (Never compare semver as strings: '1.10.0' >= '1.3.0' is false.)
  const vfile = readFileSync(new URL('../VERSION', import.meta.url), 'utf8').trim();
  check('/version build == VERSION', b.build === vfile, `${b.build} vs ${vfile}`);
}

section('C. /health detects broken config instead of pretending');
{
  globalThis.fetch = makeFetch();
  const healthy = await (await worker.fetch(req('/health'), BASE_ENV())).json();
  check('healthy env -> ok:true', healthy.ok === true, JSON.stringify(healthy.issues));

  const broken = BASE_ENV(); delete broken.BOT_TOKEN; delete broken.TARGET_CHANNEL_ID;
  globalThis.fetch = makeFetch();
  const h2 = await (await worker.fetch(req('/health'), broken)).json();
  check('missing bot token -> ok:false', h2.ok === false);
  check('issues name the missing var', JSON.stringify(h2.issues).includes('BOT_TOKEN'), h2.issues);
  check('no secret value is echoed back', !JSON.stringify(h2).includes('AAF-mock-token'));
}

section('D. /cron-selftest never fires');
{
  const rec = [];
  globalThis.fetch = makeFetch({ record: rec });
  const r = await worker.fetch(req('/cron-selftest'), BASE_ENV());
  const b = await r.json();
  check('reports ok:false when dispatch vars absent', b.ok === false, JSON.stringify(b.issues));
  check('made zero network calls', rec.length === 0, rec.length);
  const env = { ...BASE_ENV(), GITHUB_DISPATCH_REPO: 'o/r', GITHUB_DISPATCH_TOKEN: 'ghp_x' };
  globalThis.fetch = makeFetch({ record: rec });
  const b2 = await (await worker.fetch(req('/cron-selftest'), env)).json();
  check('ok:true with dispatch config', b2.ok === true, JSON.stringify(b2.issues));
  check('still zero calls', rec.length === 0, rec.length);
}

section('E. /cron-run auth + dispatch payload');
{
  const env = { ...BASE_ENV(), GITHUB_DISPATCH_REPO: 'o/r', GITHUB_DISPATCH_TOKEN: 'ghp_x' };
  globalThis.fetch = makeFetch();
  const noKey = await worker.fetch(req('/cron-run'), env);
  check('no key -> 401', noKey.status === 401, noKey.status);
  const wrongKey = await worker.fetch(req('/cron-run?key=nope'), env);
  check('wrong key -> 401', wrongKey.status === 401, wrongKey.status);

  const rec = [];
  globalThis.fetch = makeFetch({ record: rec });
  const ok = await worker.fetch(req('/cron-run?key=airadar_7f3c9b21e4'), env);
  const body = await ok.json();
  check('correct key -> 200', ok.status === 200, ok.status);
  check('dispatched to the right endpoint', rec[0].url.includes('/actions/workflows/') && rec[0].url.endsWith('/dispatches'), rec[0].url);
  check('body carries ref', JSON.parse(rec[0].body).ref === 'main' || JSON.parse(rec[0].body).ref != null);

  globalThis.fetch = makeFetch({ ghStatus: 401 });
  const unauth = await worker.fetch(req('/cron-run?key=airadar_7f3c9b21e4'), env);
  check('PAT rejected -> 502 with hint', unauth.status === 502 && (await unauth.json()).error.includes('PAT'), unauth.status);
  globalThis.fetch = makeFetch({ ghStatus: 404 });
  const nf = await (await worker.fetch(req('/cron-run?key=airadar_7f3c9b21e4'), env)).json();
  check('404 maps to a repo-visibility hint', /not found|visible/i.test(nf.error), nf.error);
}

/* --------------------------------------------------------------- webhook */
section('F. webhook auth (header, not query)');
{
  globalThis.fetch = makeFetch();
  const noHeader = await worker.fetch(wh({}, { secret: null }), BASE_ENV());
  check('no secret header -> 403', noHeader.status === 403, noHeader.status);
  const wrong = await worker.fetch(wh({}, { secret: 'wrong-secret' }), BASE_ENV());
  check('wrong secret header -> 403', wrong.status === 403, wrong.status);
  const good = await worker.fetch(wh({}), BASE_ENV());
  check('correct secret header -> 200', good.status === 200, good.status);
  const getInstead = await worker.fetch(req('/webhook'), BASE_ENV());
  check('GET /webhook falls through to the status page', getInstead.status === 200);
  const noSecretConfigured = await worker.fetch(wh({}, { secret: null }),
    { ...BASE_ENV(), WEBHOOK_SECRET: '' });
  const noSecretBody = await noSecretConfigured.text();
  check('missing WEBHOOK_SECRET -> 500 and names the var',
    noSecretConfigured.status === 500 && noSecretBody.includes('WEBHOOK_SECRET'),
    `${noSecretConfigured.status} ${noSecretBody.slice(0, 60)}`);
  const garbage = await worker.fetch(wh({}), { ...BASE_ENV(), REFERRAL_KV: null });
  check('missing KV binding -> 500 and names the binding',
    garbage.status === 500 && (await garbage.text()).includes('REFERRAL_KV'), garbage.status);
}

section('G. malformed updates are rejected cleanly (not silently 403)');
const MALFORMED = [
  ['{}', 200], ['null', 200], ['[]', 200], ['{"message":null}', 200], ['{"message":{}}', 200],
  ['{"message":{"text":null}}', 200],
  ['{"message":{"text":"","chat":{"id":1,"type":"private"},"from":{"id":2}}}', 200],
  ['{"message":{"text":"/start","chat":null,"from":null}}', 200],
  ['{"message":{"text":"/start","chat":{"id":"not-a-number"},"from":{"id":"x"}}}', 200],
  ['{"callback_query":{}}', 200], ['{"chat_member":{}}', 200],
  ['{"edited_message":{"text":"hi"}}', 200],
  ['not json at all', 400],
  ['{"message":{"text":"' + 'x'.repeat(50000) + '"}}', 200],
];
for (const [body, expected] of MALFORMED) {
  globalThis.fetch = makeFetch();
  let status = 0, threw = null;
  try { status = (await worker.fetch(wh(body), BASE_ENV())).status; }
  catch (e) { threw = e.message; }
  check(`update ${body.slice(0, 34)} -> ${expected}`, !threw && status === expected, threw || status);
}

section('H. Telegram failures never fake success, never retry-storm');
for (const [label, opts] of [
  ['400 chat not found', { tgOk: false, tgStatus: 400 }],
  ['429 rate limited', { tgOk: false, tgStatus: 429 }],
  ['500 telegram down', { tgOk: false, tgStatus: 500 }],
  ['fetch throws (network)', { throwOnFetch: true }],
]) {
  globalThis.fetch = makeFetch(opts);
  const kv = makeKV();
  let status = 0, body = '', threw = null;
  try {
    const r = await worker.fetch(wh({ message: { text: '/start', chat: { id: 42, type: 'private' }, from: { id: 42 } } }), { ...BASE_ENV(), REFERRAL_KV: kv });
    status = r.status; body = await r.text();
  } catch (e) { threw = e.message; }
  // 200 so Telegram does not redeliver the same update forever
  check(`${label}: contained, no 5xx`, !threw && status === 200, threw || status);
  // a network error's message contains the bot-token URL
  check(`${label}: bot token never echoed`, !body.includes('AAF-mock-token'), body.slice(0, 40));
  const rec = JSON.parse(kv._store.get('user:42') || '{}');
  check(`${label}: failed invite link not stored as real`, !rec.invite_link, rec.invite_link);
}

section('I. KV outage is contained');
for (const mode of ['getThrows', 'putThrows']) {
  const env = { ...BASE_ENV(), REFERRAL_KV: makeKV({ [mode]: true }) };
  globalThis.fetch = makeFetch();
  let threw = null, status = 0;
  try {
    status = (await worker.fetch(wh({ message: { text: '/start', chat: { id: 42, type: 'private' }, from: { id: 42 } } }), env)).status;
  } catch (e) { threw = e.message; }
  check(`KV ${mode} contained`, !threw && status === 200, threw || status);
}

section('J. /selftest contract');
{
  globalThis.fetch = makeFetch();
  const r = await worker.fetch(req('/selftest?key=wrong&chat=42'), BASE_ENV());
  check('wrong key -> 401', r.status === 401, r.status);
  const rec = [];
  globalThis.fetch = makeFetch({ record: rec });
  const body = await (await worker.fetch(req('/selftest?key=airadar_7f3c9b21e4&chat=42'), BASE_ENV())).text();
  check('/selftest returns steps', /createChatInviteLink|steps/i.test(body), body.slice(0, 60));
  check('/selftest creates an invite link', rec.some(c => c.url.includes('createChatInviteLink')));
  check('/selftest revokes it again', rec.some(c => c.url.includes('revokeChatInviteLink')));
  check('/selftest sends a message', rec.some(c => c.url.includes('sendMessage')));
}

section('K. no secret leaks into any response body');
{
  globalThis.fetch = makeFetch();
  const bodies = [];
  for (const p of ['/', '/vault', '/health', '/version', '/cron-selftest', '/nope']) {
    bodies.push(await (await worker.fetch(req(p), BASE_ENV())).text());
  }
  const blob = bodies.join('\n');
  check('BOT_TOKEN value absent', !blob.includes('AAF-mock-token'));
  check('WEBHOOK_SECRET value absent', !blob.includes('airadar_7f3c9b21e4'));
  check('/vault renders', blob.includes('html'));
}

section('L. cron handler');
{
  const env = { ...BASE_ENV(), GITHUB_DISPATCH_REPO: 'o/r', GITHUB_DISPATCH_TOKEN: 'ghp_x' };
  const rec = [];
  globalThis.fetch = makeFetch({ record: rec });
  await worker.scheduled({ cron: '17 4,10,16 * * *' }, env, {});
  check('daily cron dispatches once', rec.length === 1, rec.length);
  check('daily cron sends no inputs', !('inputs' in JSON.parse(rec[0].body)), rec[0].body);
  const rec2 = [];
  globalThis.fetch = makeFetch({ record: rec2 });
  await worker.scheduled({ cron: '23 17 * * 0' }, env, {});
  check('digest cron sends mode=digest', JSON.parse(rec2[0].body).inputs?.mode === 'digest', rec2[0].body);
  const rec3 = [];
  globalThis.fetch = makeFetch({ record: rec3 });
  await worker.scheduled({ cron: 'x' }, { ...env, GITHUB_DISPATCH_TOKEN: '' }, {});
  check('missing token -> zero calls', rec3.length === 0, rec3.length);
  await worker.scheduled({ cron: 'x' }, { ...env, AIRADAR_CRON_ENABLED: 'false' }, {});
  check('disabled -> zero calls', rec3.length === 0, rec3.length);
  let thrown = null;
  try { await worker.scheduled({}, env, {}); } catch (e) { thrown = e.message; }
  check('missing event.cron does not throw', thrown === null, thrown);
}

section('M. referral engine: /start -> joins -> unlock');
{
  const kv = makeKV();
  const env = { ...BASE_ENV(), REFERRAL_KV: kv };
  const send = (update) => worker.fetch(wh(update), env);
  const join = (refLink, userId, isBot = false) => send({
    chat_member: {
      chat: { id: -1005976225416 },
      old_chat_member: { status: 'left', user: { id: userId } },
      new_chat_member: { status: 'member', user: { id: userId, is_bot: isBot } },
      invite_link: { invite_link: refLink },
    },
  });

  globalThis.fetch = makeFetch();
  const r = await send({ message: { text: '/start', chat: { id: 111, type: 'private' }, from: { id: 111, first_name: 'Ref' } } });
  check('/start returns 200', r.status === 200, r.status);
  const refData = JSON.parse(kv._store.get('user:111') || '{}');
  check('user record created', String(refData.user_id) === '111', JSON.stringify(refData).slice(0, 70));
  const link = refData.invite_link;
  check('invite link stored on the record', !!link, link);
  check('link indexed back to referrer', kv._store.get('link:' + link) === '111', kv._store.get('link:' + link));

  for (const uid of [201, 202, 203]) { globalThis.fetch = makeFetch(); await join(link, uid); }
  const after = JSON.parse(kv._store.get('user:111'));
  check('3 joins counted', after.invites_count === 3, after.invites_count);
  check('vault unlocked at REQUIRED_INVITES', after.vault_unlocked === true);
  const board = JSON.parse(kv._store.get('leaderboard') || '[]');
  check('leaderboard has the referrer', board.some(b => String(b.user_id) === '111'), JSON.stringify(board).slice(0, 60));

  globalThis.fetch = makeFetch(); await join(link, 201);
  check('repeat join by same user not double-counted', JSON.parse(kv._store.get('user:111')).invites_count === 3);
  globalThis.fetch = makeFetch(); await join(link, 111);
  check('self-referral ignored', JSON.parse(kv._store.get('user:111')).invites_count === 3);
  globalThis.fetch = makeFetch(); await join(link, 555, true);
  check('bot join ignored', JSON.parse(kv._store.get('user:111')).invites_count === 3);
  globalThis.fetch = makeFetch();
  const unknown = await join('https://t.me/+unknownlink', 999);
  check('unknown invite link ignored', unknown.status === 200);
  globalThis.fetch = makeFetch();
  const foreign = await send({ chat_member: { chat: { id: -100999 }, old_chat_member: { status: 'left' },
    new_chat_member: { status: 'member', user: { id: 777 } }, invite_link: { invite_link: link } } });
  check('join in a different chat ignored', foreign.status === 200);

  // /stats and /leaderboard must not crash
  for (const cmd of ['/stats', '/leaderboard', '/id', '/unknown']) {
    globalThis.fetch = makeFetch();
    const r2 = await send({ message: { text: cmd, chat: { id: 111, type: 'private' }, from: { id: 111 } } });
    check(`${cmd} handled`, r2.status === 200, r2.status);
  }
}

/* ----------------------------------------------------------------- result */
console.log('\n' + '='.repeat(60));
const total = pass + fails.length;
console.log(`PASS ${pass}/${total}`);
if (fails.length) {
  console.log('FAILURES:');
  fails.forEach(f => console.log('  ✗', f));
  process.exit(1);
}
console.log('all worker stress checks passed');
