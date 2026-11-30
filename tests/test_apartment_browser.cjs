const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

const html = readFileSync(join(__dirname, '../presentation/apartment.html'), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const origin = 'http://127.0.0.1:8001';
const selection = 'a'.repeat(32);
const flush = () => new Promise(setImmediate);

function browserFixture() {
  const calls = [];
  const elements = new Map();
  const intervals = new Map();
  let nextInterval = 0;
  const get = id => {
    if (!elements.has(id)) elements.set(id, {
      value: '', dataset: {}, attributes: {}, classList: { add() {}, toggle() {} },
      setAttribute(name, value) { this.attributes[name] = value; },
      addEventListener(name, handler) { this[name] = handler; },
    });
    return elements.get(id);
  };
  get('runtime-status').querySelectorAll = () => [get('persona'), get('resident-action')];
  get('refresh').checked = true;
  const window = { location: { origin }, addEventListener(name, handler) { this[name] = handler; } };
  vm.runInNewContext(script, {
    document: { getElementById: get }, window, URL, AbortController,
    clearInterval(id) { intervals.delete(id); },
    setInterval(handler) { intervals.set(++nextInterval, handler); return nextInterval; },
    fetch(url, options) { return new Promise(resolve => calls.push({ url: url.href, options, resolve })); },
  });
  return {
    calls, get, window,
    tick() { for (const callback of [...intervals.values()]) callback(); },
    connect() { get('token').value = 'fixture-key'; get('connect').click(); },
    reply(index, data, status = 200) {
      calls[index].resolve({ status, ok: status === 200, json: async () => data });
    },
  };
}

function snapshot(cue = null) {
  const neutral = { visual_state: 'offline', activity_label: 'Offline' };
  return {
    activity: 'provider_unavailable',
    persona: { persona_id: 'murr', display_name: 'Murr', resident_action: { kind: 'idle' } },
    ambient_presence: { enabled: cue !== null, selection, ...(cue ? { neutral_presentation: neutral } : {}) },
    presentation: cue ? { visual_state: cue, activity_label: cue } : neutral,
  };
}

test('pausing drops a timed visual and a late reply stays neutral', async () => {
  const { calls, get, tick, connect, reply } = browserFixture();
  connect();
  reply(0, snapshot('resting'));
  await flush();
  assert.equal(get('resident').dataset.state, 'resting');
  tick();
  assert.equal(calls.length, 2);
  get('refresh').checked = false;
  get('refresh').change();
  assert.equal(get('resident').dataset.state, 'offline');
  assert.match(get('ambient-toggle').textContent, /On$/);
  tick();
  assert.equal(calls.length, 2);
  reply(1, snapshot('resting'));
  await flush();
  assert.equal(get('resident').dataset.state, 'offline');
  get('refresh').checked = true;
  get('refresh').change();
  assert.equal(calls.length, 3);
  assert.equal(get('resident').dataset.state, 'offline');
  reply(2, snapshot('reading'));
  await flush();
  assert.equal(get('resident').dataset.state, 'reading');
});

test('toggle uses the confirmed same-origin connection and does not retry a refusal', async () => {
  const { calls, get, tick, connect, reply } = browserFixture();
  get('conversation').value = 'test-conversation';
  connect();
  reply(0, snapshot());
  await flush();
  get('ambient-toggle').click();
  const { url, options } = calls[1];
  assert.equal(url, origin + '/v1/starfur/ambient-presence');
  assert.equal(options.method, 'POST');
  assert.equal(options.mode, 'same-origin');
  assert.equal(options.redirect, 'error');
  assert.equal(options.headers.Authorization, 'Bearer fixture-key');
  assert.equal(options.headers['X-StarFur-Conversation'], 'test-conversation');
  assert.deepEqual(JSON.parse(options.body), { enabled: true, selection });
  tick();
  assert.equal(calls.length, 2);
  reply(1, {}, 403);
  await flush();
  assert.match(get('ambient-status').textContent, /no automatic retry/);
  assert.equal(calls.length, 3);
  assert.equal(calls[2].options.method, undefined);
  assert.equal(calls[2].url, origin + '/v1/starfur/resident-snapshot');
  reply(2, snapshot());
  await flush();
  assert.match(get('ambient-toggle').textContent, /Off$/);
});

test('editing the conversation aborts and invalidates a late toggle reply', async () => {
  const { calls, get, tick, connect, reply } = browserFixture();
  connect();
  reply(0, snapshot());
  await flush();
  get('ambient-toggle').click();
  get('conversation').value = 'different-conversation';
  get('conversation').input();
  assert.equal(calls[1].options.signal.aborted, true);
  reply(1, {}, 200);
  await flush();
  tick();
  assert.equal(calls.length, 2);
  assert.equal(get('ambient-toggle').disabled, true);
  assert.match(get('status').textContent, /Click Connect/);
});

test('visible and accessible labels agree even when the sprite is unavailable', async () => {
  const { get, connect, reply } = browserFixture();
  assert.match(html, /id="resident"[^>]*role="img"/);
  assert.match(html, /id="resident-art"[^>]*alt=""/);
  get('resident-art').dataset.failed = 'true';
  connect();
  reply(0, snapshot('resting'));
  await flush();
  assert.equal(get('resident-art').hidden, true);
  assert.equal(get('resident').attributes['aria-label'], 'Murr: resting');
  assert.equal(get('activity').textContent, 'resting');
  get('refresh').checked = false;
  get('refresh').change();
  assert.equal(get('resident').attributes['aria-label'], 'Murr: Offline');
  assert.equal(get('activity').textContent, 'Offline');
  get('conversation').input();
  assert.equal(get('resident').attributes['aria-label'], 'Resident placeholder');
});
