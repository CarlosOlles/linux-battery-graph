// Pure chart logic for index.html: no DOM and no Chart.js, so Node can test it
// (tests/js/). In the browser the functions become globals; under Node they are
// exported with module.exports.

// Citrine is the page's single accent, so it marks charging; discharging is a
// neutral light grey; red is reserved for the low-battery status alone.
const COLOR_CHARGING    = '#e5ff5d';
const COLOR_DISCHARGING = '#c9c9c9';
const COLOR_LOW         = '#ff6b57';
const COLOR_OFFLINE     = '#565656';
const GAP_THRESHOLD_MS  = 5 * 60 * 1000; // 5 minutes

// "Full" counts as green at any level: laptops with a charge limit report Full
// at 80%, and the matplotlib renderer already draws Full in the charging colour.
function segmentColor(status, capacity, threshold) {
  if (capacity < threshold) return COLOR_LOW;
  if (status === 'Charging' || status === 'Full' || capacity >= 100) return COLOR_CHARGING;
  return COLOR_DISCHARGING;
}

// Splits the records into runs of one colour. A gap longer than
// GAP_THRESHOLD_MS becomes a grey offline segment between the two readings.
// Each new run starts with the previous run's last point so the line is joined.
function buildSegments(records, threshold) {
  const segments = [];
  let current = null;

  for (let i = 0; i < records.length; i++) {
    const rec   = records[i];
    const color = segmentColor(rec.status, rec.capacity, threshold);
    const ts    = new Date(rec.timestamp).getTime();

    if (i > 0) {
      const prev   = records[i - 1];
      const prevTs = new Date(prev.timestamp).getTime();

      if (ts - prevTs > GAP_THRESHOLD_MS) {
        if (current) segments.push(current);
        segments.push({
          color:   COLOR_OFFLINE,
          offline: true,
          points:  [
            { x: prevTs, y: prev.capacity },
            { x: ts,     y: rec.capacity  },
          ],
        });
        current = null;
      }
    }

    if (!current || current.color !== color) {
      const newSeg = { color, offline: false, points: [] };
      if (current && current.points.length > 0) {
        const lastPt = current.points[current.points.length - 1];
        if (lastPt && lastPt.y !== null) {
          newSeg.points.push({ ...lastPt });
        }
        segments.push(current);
      }
      current = newSeg;
    }

    current.points.push({ x: ts, y: rec.capacity });
  }
  if (current) segments.push(current);

  return segments;
}

// The x-axis range for the chosen window, ending now. Fixing min and max keeps
// the axis at the full window even when the data covers only part of it.
function timeWindow(hours, nowMs) {
  return { min: nowMs - hours * 60 * 60 * 1000, max: nowMs };
}

// The collector logs whole percentages once a minute, so a slow discharge is a
// staircase (60,60,59,59,...). Drawing one point per step turns it back into a
// slope, even when idle use stretches a step to several minutes. Runs of
// LONG_RUN points (20 minutes at the default interval) or more keep both ends,
// so a real plateau such as Full at 100% for an hour stays flat. The segment's
// own ends are always kept.
const LONG_RUN = 20;

function smoothSteps(points) {
  if (points.length <= 2) return points.slice();
  const keep = new Set([0, points.length - 1]);
  let start = 0;
  for (let i = 1; i <= points.length; i++) {
    if (i < points.length && points[i].y === points[start].y) continue;
    const end = i - 1;
    if (end - start + 1 >= LONG_RUN) {
      keep.add(start);
      keep.add(end);
    } else {
      keep.add(Math.floor((start + end) / 2));
    }
    start = i;
  }
  return [...keep].sort((a, b) => a - b).map(i => points[i]);
}

// Figures for the header: latest, lowest and highest reading in the window,
// how many collection gaps there were, and how long the laptop spent offline
// and below the low-battery threshold.
function summarize(records, threshold) {
  if (!records.length) return null;
  let min = records[0];
  let max = records[0];
  let gaps = 0;
  let offlineMs = 0;
  let lowMs = 0;
  for (let i = 1; i < records.length; i++) {
    const rec  = records[i];
    const prev = records[i - 1];
    if (rec.capacity < min.capacity) min = rec;
    if (rec.capacity > max.capacity) max = rec;
    const dt = new Date(rec.timestamp).getTime() - new Date(prev.timestamp).getTime();
    if (dt > GAP_THRESHOLD_MS) {
      gaps += 1;
      offlineMs += dt;
    } else if (prev.capacity < threshold) {
      lowMs += dt;
    }
  }
  return { latest: records[records.length - 1], min, max, gaps, offlineMs, lowMs };
}

// "45 min", "3 h", "2 h 05 min". Rounds to the minute.
function formatDuration(ms) {
  const total = Math.round(ms / 60000);
  const h = Math.floor(total / 60);
  const m = total % 60;
  if (h === 0) return `${m} min`;
  if (m === 0) return `${h} h`;
  return `${h} h ${String(m).padStart(2, '0')} min`;
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    COLOR_CHARGING,
    COLOR_DISCHARGING,
    COLOR_LOW,
    COLOR_OFFLINE,
    GAP_THRESHOLD_MS,
    segmentColor,
    buildSegments,
    timeWindow,
    LONG_RUN,
    smoothSteps,
    summarize,
    formatDuration,
  };
}
