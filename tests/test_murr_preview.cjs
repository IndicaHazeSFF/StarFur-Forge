const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { resolve } = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const html = readFileSync(resolve(__dirname, '../Assets/Murr/Preview/murr-preview.html'), 'utf8');
const script = html.match(/<script>([\s\S]+)<\/script>/)[1];

function fixture(width, height, { size = 32, valid = true } = {}) {
  const header = Buffer.alloc(24);
  if (valid) Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]).copy(header);
  header.writeUInt32BE(13, 8);
  header.write('IHDR', 12);
  header.writeUInt32BE(width, 16);
  header.writeUInt32BE(height, 20);
  return {
    width, height, size,
    slice(start, end) {
      assert.deepEqual([start, end], [0, 24]);
      return { arrayBuffer: async () => Uint8Array.from(header).buffer };
    },
  };
}

function image(file) {
  return { width: file.width, height: file.height, closed: false,
    close() { assert.equal(this.closed, false); this.closed = true; },
  };
}

function harness(decode = async file => image(file)) {
  const fields = new Map(), draws = [], decoded = [];
  const ctx = {
    setTransform() { draws.length = 0; },
    drawImage(...args) { draws.push(args); },
    fillText() {}, beginPath() {}, moveTo() {}, lineTo() {}, stroke() {},
  };
  function get(id) {
    if (!fields.has(id)) {
      fields.set(id, {
        value: ({ background: 'checker', height: '140', 'hair-style': 'none' })[id] || '',
        checked: id === 'show-anchor', style: {}, dataset: {}, disabled: false,
        options: ['none', 'current-hair', 'ponytail'].map(value => ({ value })),
        addEventListener(name, listener) { this[name] = listener; },
        getContext() { return ctx; },
        getBoundingClientRect() { return { left: 0, top: 0, width: 324, height: 184 }; },
      });
    }
    return fields.get(id);
  }
  const window = { devicePixelRatio: 2, addEventListener(name, listener) { this[name] = listener; } };
  vm.runInNewContext(script, {
    window,
    document: { getElementById: get },
    createImageBitmap(file) { decoded.push(file); return decode(file); },
    fetch() { assert.fail('The standalone preview must not fetch from the network.'); },
  });
  function load(slot, file) {
    const element = get(slot);
    element.files = [file];
    return element.change({ target: element });
  }
  return { get, draws, decoded, load, window };
}

test('offline shell has no remote dependencies and blocks connections', () => {
  assert.match(html, /connect-src 'none'/);
  assert.doesNotMatch(html, /<(?:img|script|link|iframe)\b[^>]*\b(?:src|href)=/i);
});

test('old preview entry points to the one canonical workbench', () => {
  const legacy = readFileSync(resolve(__dirname, '../presentation/murr-preview.html'), 'utf8');
  assert.match(legacy, /href="\.\.\/Assets\/Murr\/Preview\/murr-preview\.html"/);
  assert.doesNotMatch(legacy, /<(?:script|canvas)\b/);
});

test('base preview preserves aspect ratio; the foot anchor is image-relative', async () => {
  const h = harness();
  assert.equal(h.get('hair-controls').disabled, true);
  await h.load('base', fixture(200, 100));
  assert.deepEqual(h.draws.map(draw => draw.slice(1)), [[22, 22, 280, 140]]);
  assert.equal(h.get('preview').width, 648);
  h.get('preview').click({ clientX: 92, clientY: 127 });
  assert.equal(h.get('anchor-x').value, '25.0');
  assert.equal(h.get('anchor-y').value, '75.0');
  h.get('height').value = '280';
  h.get('height').change();
  assert.deepEqual(h.draws.map(draw => draw.slice(1)), [[22, 22, 560, 280]]);
  assert.equal(h.get('anchor-y').value, '75.0');
  h.get('background').value = 'light';
  h.get('background').change();
  assert.equal(h.get('stage').dataset.background, 'light');
});

test('only one registered hair overlay is drawn, and only over an opted-in clean head', async () => {
  const h = harness();
  await h.load('base', fixture(200, 100));
  await h.load('ponytail', fixture(200, 100));
  assert.equal(h.decoded.length, 1);
  h.get('clean-head').checked = true;
  h.get('clean-head').change();
  await h.load('ponytail', fixture(149, 100));
  assert.match(h.get('status').textContent, /match the base canvas/);
  assert.equal(h.decoded.length, 1);
  await h.load('current-hair', fixture(200, 100));
  const current = h.draws[1][0];
  await h.load('ponytail', fixture(200, 100));
  const ponytail = h.draws[1][0];
  assert.notEqual(ponytail, current);
  assert.equal(h.draws.length, 2);
  assert.deepEqual(h.draws[0].slice(1), h.draws[1].slice(1));
  h.get('hair-style').value = 'current-hair';
  h.get('hair-style').change();
  assert.equal(h.draws[1][0], current);
  h.get('clean-head').checked = false;
  h.get('clean-head').change();
  assert.equal(h.draws.length, 1);
  assert.equal(current.closed, true);
  assert.equal(ponytail.closed, true);
});

test('bad PNG envelope is refused before decode and keeps last good base', async () => {
  const h = harness();
  await h.load('base', fixture(200, 100));
  const base = h.draws[0][0];
  for (const file of [fixture(0, 100), fixture(4096, 4096), fixture(4100, 2),
    fixture(200, 100, { valid: false }), fixture(200, 100, { size: 16 * 1024 * 1024 + 1 })]) {
    await h.load('base', file);
    assert.match(h.get('status').textContent, /not loaded/);
  }
  assert.equal(h.decoded.length, 1);
  assert.equal(h.draws[0][0], base);
  assert.equal(base.closed, false);
});

test('replacing a base drops stale hair and clearing rejects late decodes', async () => {
  let complete;
  const h = harness(file => file.delayed ? new Promise(resolve => { complete = resolve; }) : image(file));
  await h.load('base', fixture(200, 100));
  const base = h.draws[0][0];
  h.get('clean-head').checked = true;
  h.get('clean-head').change();
  await h.load('ponytail', fixture(200, 100));
  const ponytail = h.draws[1][0];
  await h.load('base', fixture(180, 110));
  const newBase = h.draws[0][0];
  assert.equal(base.closed, true);
  assert.equal(ponytail.closed, true);
  assert.equal(h.draws.length, 1);
  assert.equal(h.get('clean-head').checked, false);
  assert.equal(h.get('hair-controls').disabled, true);

  const file = { ...fixture(200, 100), delayed: true };
  const loading = h.load('base', file);
  await new Promise(setImmediate);
  h.get('clear').click();
  const late = image(file);
  complete(late);
  await loading;
  assert.equal(late.closed, true);
  assert.equal(newBase.closed, true);
  assert.equal(h.draws.length, 0);
  assert.equal(h.get('status').textContent, 'Choose a local PNG to begin.');
});
