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

// ── smoothSteps ───────────────────────────────────────────────────────────────

function pts(values) {
  return values.map((y, i) => ({ x: T0 + i * MIN, y }));
}

test('smoothSteps: short runs of one value keep only their middle point', () => {
  // 60,60,59,59,58,58 is a staircase; one point per step draws a straight slope.
  const out = logic.smoothSteps(pts([60, 60, 59, 59, 58, 58]));
  assert.deepEqual(out.map(p => p.y), [60, 59, 58, 58]);
});

test('smoothSteps: keeps the first and last point of the segment', () => {
  const input = pts([60, 60, 59, 59]);
  const out = logic.smoothSteps(input);
  assert.deepEqual(out[0], input[0]);
  assert.deepEqual(out[out.length - 1], input[input.length - 1]);
});

test('smoothSteps: a long plateau keeps both ends so it stays flat', () => {
  const plateau = Array(logic.LONG_RUN).fill(100);
  const out = logic.smoothSteps(pts([99, ...plateau, 99]));
  const last = logic.LONG_RUN + 1;
  assert.deepEqual(out.map(p => p.x - T0), [0, 1, last - 1, last].map(m => m * MIN));
});

test('smoothSteps: a slow discharge of six minutes per step still becomes a slope', () => {
  const six = v => Array(6).fill(v);
  const out = logic.smoothSteps(pts([...six(60), ...six(59), ...six(58)]));
  assert.deepEqual(out.map(p => p.y), [60, 60, 59, 58, 58]);
});

test('smoothSteps: two points or fewer come back unchanged', () => {
  assert.deepEqual(logic.smoothSteps(pts([50, 49])), pts([50, 49]));
  assert.deepEqual(logic.smoothSteps([]), []);
});

// ── summarize ─────────────────────────────────────────────────────────────────

test('summarize: no records gives null', () => {
  assert.equal(logic.summarize([], 30), null);
});

test('summarize: reports latest, lowest, highest and time offline', () => {
  const s = logic.summarize([
    rec(0, 80, 'Discharging'),
    rec(1, 79, 'Discharging'),
    rec(31, 20, 'Discharging'),   // 30-minute gap
    rec(32, 25, 'Charging'),
  ], 30);
  assert.equal(s.latest.capacity, 25);
  assert.equal(s.min.capacity, 20);
  assert.equal(s.max.capacity, 80);
  assert.equal(s.gaps, 1);
  assert.equal(s.offlineMs, 30 * MIN);
  assert.equal(s.lowMs, 1 * MIN);
});

// ── formatDuration ────────────────────────────────────────────────────────────

test('formatDuration: minutes, whole hours and hours with minutes', () => {
  assert.equal(logic.formatDuration(0), '0 min');
  assert.equal(logic.formatDuration(45 * MIN), '45 min');
  assert.equal(logic.formatDuration(180 * MIN), '3 h');
  assert.equal(logic.formatDuration(125 * MIN), '2 h 05 min');
});
