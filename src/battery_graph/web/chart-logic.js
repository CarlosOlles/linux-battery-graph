// Pure chart logic for index.html: no DOM and no Chart.js, so Node can test it
// (tests/js/). In the browser the functions become globals; under Node they are
// exported with module.exports.

const COLOR_CHARGING    = '#4ade80';
const COLOR_DISCHARGING = '#facc15';
const COLOR_LOW         = '#ef4444';
const COLOR_OFFLINE     = '#475569';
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
  };
}
