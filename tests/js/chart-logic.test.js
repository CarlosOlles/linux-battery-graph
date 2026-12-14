// Tests for src/battery_graph/web/chart-logic.js. Run with: make test-js
// (node --test tests/js/). Needs Node 18+, no npm packages.

const test   = require('node:test');
const assert = require('node:assert/strict');
const path   = require('node:path');

const logic = require(path.join(__dirname, '..', '..', 'src', 'battery_graph', 'web', 'chart-logic.js'));
const {
  COLOR_CHARGING, COLOR_DISCHARGING, COLOR_LOW, COLOR_OFFLINE,
  segmentColor, buildSegments,
} = logic;

const T0 = Date.parse('2026-12-14T10:00:00Z');
const MIN = 60 * 1000;

function rec(minute, capacity, status) {
  return { timestamp: new Date(T0 + minute * MIN).toISOString(), capacity, status };
}

// ── segmentColor ──────────────────────────────────────────────────────────────

test('segmentColor: below the threshold is red whatever the status', () => {
  assert.equal(segmentColor('Charging', 20, 30), COLOR_LOW);
});

test('segmentColor: charging is green', () => {
  assert.equal(segmentColor('Charging', 50, 30), COLOR_CHARGING);
});

test('segmentColor: discharging is yellow', () => {
  assert.equal(segmentColor('Discharging', 50, 30), COLOR_DISCHARGING);
});

test('segmentColor: 100% is green whatever the status', () => {
  assert.equal(segmentColor('Not charging', 100, 30), COLOR_CHARGING);
});

test('segmentColor: Full below 100% is green, as with a charge limit at 80%', () => {
  assert.equal(segmentColor('Full', 80, 30), COLOR_CHARGING);
});

test('segmentColor: Full below the threshold is still red', () => {
  assert.equal(segmentColor('Full', 20, 30), COLOR_LOW);
});

// ── buildSegments ─────────────────────────────────────────────────────────────

test('buildSegments: no records gives no segments', () => {
  assert.deepEqual(buildSegments([], 30), []);
});

test('buildSegments: one status gives one segment with every point', () => {
  const segs = buildSegments([rec(0, 60, 'Discharging'), rec(1, 59, 'Discharging')], 30);
  assert.equal(segs.length, 1);
  assert.equal(segs[0].color, COLOR_DISCHARGING);
  assert.deepEqual(segs[0].points, [{ x: T0, y: 60 }, { x: T0 + MIN, y: 59 }]);
});

test('buildSegments: a colour change starts a segment joined to the previous one', () => {
  const segs = buildSegments([rec(0, 60, 'Discharging'), rec(1, 61, 'Charging')], 30);
  assert.equal(segs.length, 2);
  assert.equal(segs[1].color, COLOR_CHARGING);
  assert.deepEqual(segs[1].points[0], { x: T0, y: 60 });
});

test('buildSegments: a gap over five minutes becomes a grey offline bridge', () => {
  const segs = buildSegments([rec(0, 60, 'Discharging'), rec(30, 55, 'Discharging')], 30);
  assert.equal(segs.length, 3);
  assert.equal(segs[1].color, COLOR_OFFLINE);
  assert.equal(segs[1].offline, true);
  assert.deepEqual(segs[1].points, [{ x: T0, y: 60 }, { x: T0 + 30 * MIN, y: 55 }]);
});

// ── timeWindow ────────────────────────────────────────────────────────────────

test('timeWindow: spans the chosen hours and ends now, whatever data exists', () => {
  const now = T0 + 120 * MIN;
  assert.deepEqual(logic.timeWindow(24, now), { min: now - 24 * 60 * MIN, max: now });
});

test('timeWindow: a 7-day window is 168 hours wide', () => {
  const { min, max } = logic.timeWindow(168, T0);
  assert.equal(max - min, 7 * 24 * 60 * MIN);
});
