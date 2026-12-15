// Static checks on src/battery_graph/web/index.html. Run with: make test-js
// (node --test tests/js/). The page is shown in the desktop window through
// battery://app/, so it must not talk to or about an HTTP server.

const test   = require('node:test');
const assert = require('node:assert/strict');
const fs     = require('node:fs');
const path   = require('node:path');

const html = fs.readFileSync(
  path.join(__dirname, '..', '..', 'src', 'battery_graph', 'web', 'index.html'), 'utf8');

test('index.html sends no shutdown beacon', () => {
  assert.doesNotMatch(html, /sendBeacon/);
  assert.doesNotMatch(html, /\/shutdown/);
  assert.doesNotMatch(html, /pagehide/);
});

test('index.html messages do not mention a server or reloading the page', () => {
  assert.doesNotMatch(html, /server/i);
  assert.doesNotMatch(html, /reload this page/i);
});

test('index.html describes a failed data load', () => {
  assert.match(html, /Couldn’t load battery data/);
});
