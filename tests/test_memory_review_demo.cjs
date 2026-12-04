const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

const html = readFileSync(join(__dirname, '../presentation/memory-review-demo.html'), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const data = html.match(/<script type="application\/json" id="demo-fixture">([\s\S]*?)<\/script>/)[1];
function fixture() {
  const items = new Map();
  const window = { addEventListener(name, callback) { this[name] = callback; } };
  let now = 0;
  function get(id) {
    if (!items.has(id)) items.set(id, {
      hidden: id === 'preview', disabled: id === 'apply', value: '',
      focus() {}, addEventListener(name, callback) { this[name] = callback; },
    });
    return items.get(id);
  }
  get('demo-fixture').textContent = data;
  vm.runInNewContext(script, {
    document: { getElementById: get }, window, performance: { now: () => now },
    setTimeout: () => 1, clearTimeout() {},
  });
  return { get, window, expire() { now += 120000; } };
}

test('card renders the shared StarFur correction as text with its exact source', () => {
  const { get } = fixture();
  const scenario = JSON.parse(data);
  get('review').click();
  assert.equal(get('scope').textContent, scenario.namespace + ' / ' + scenario.fact);
  assert.equal(get('old-value').textContent, scenario.before);
  assert.equal(get('new-value').textContent, scenario.after);
  assert.equal(get('effective').textContent, scenario.effective_at);
  assert.equal(get('source').textContent, scenario.evidence_ref);
  assert.match(get('new-value').textContent, /stage and commit/);
});

test('card is standalone and does not offer a network or form path', () => {
  assert.match(html, /connect-src 'none'; form-action 'none'/);
  assert.doesNotMatch(html, /<(form|iframe|link)\b|<script[^>]+src=|\b(fetch|XMLHttpRequest|localStorage|sessionStorage)\b/i);
});

test('only an open preview and exact phrase can simulate confirmation once', () => {
  const { get } = fixture();
  get('apply').click();
  assert.equal(get('preview').hidden, true);
  get('review').click();
  get('phrase').value = 'confirm demo';
  get('phrase').input();
  assert.equal(get('apply').disabled, true);
  get('apply').click();
  assert.equal(get('preview').hidden, false);
  get('phrase').value = 'CONFIRM DEMO';
  get('phrase').input();
  get('apply').click();
  assert.equal(get('phrase').value, '');
  assert.equal(get('preview').hidden, true);
  assert.match(get('status').textContent, /preview only/);
  get('apply').click();
  assert.match(get('status').textContent, /preview only/);
});

test('expiry guard works with a delayed timer callback', () => {
  const { get, expire } = fixture();
  get('review').click();
  get('phrase').value = 'CONFIRM DEMO';
  get('phrase').input();
  expire();
  get('apply').click();
  assert.match(get('status').textContent, /expired/);
  assert.equal(get('apply').disabled, true);
});

test('cancel and page hide discard pending confirmation', () => {
  const { get, window } = fixture();
  for (const close of [() => get('cancel').click(), () => window.pagehide()]) {
    get('review').click();
    get('phrase').value = 'CONFIRM DEMO';
    get('phrase').input();
    close();
    assert.equal(get('phrase').value, '');
    assert.equal(get('preview').hidden, true);
    get('apply').click();
    assert.doesNotMatch(get('status').textContent, /Confirmed/);
  }
});
