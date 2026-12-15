import sys
import warnings
from datetime import datetime

import matplotlib.dates as mdates
import matplotlib.lines as mlines
import matplotlib.pyplot as plt

from battery_graph.config import Config
from battery_graph.schema import BatteryRecord


def color_for_record(record: BatteryRecord, config: Config) -> str:
    if record.capacity < config.low_battery_threshold:
        return config.color_low_battery
    elif record.status == "Charging":
        return config.color_charging
    elif record.status == "Discharging":
        return config.color_discharging
    elif record.status == "Full":
        return config.color_charging
    else:
        return config.fallback_color


class GraphRenderer:
    def __init__(self, config: Config, gap_threshold_seconds: int = 300) -> None:
        self._config = config
        self._gap_threshold_seconds = gap_threshold_seconds

    def render(self, records: list[BatteryRecord]) -> None:
        warnings.warn(
            "GraphRenderer is deprecated and will be removed in a future version. "
            "Use the desktop window instead (the default: run battery-graph without --no-web). "
            "Pass --no-web only for headless/CI environments.",
            DeprecationWarning,
            stacklevel=2,
        )
        if not records:
            print("No battery data available to display.", file=sys.stderr)
            return

        colors = [color_for_record(r, self._config) for r in records]

        # Segment records into consecutive runs sharing the same color,
        # breaking also when the time gap between records exceeds the threshold.
        segments: list[tuple[list[BatteryRecord], str]] = []
        seg_records: list[BatteryRecord] = [records[0]]
        seg_color: str = colors[0]

        for i in range(1, len(records)):
            prev = records[i - 1]
            curr = records[i]
            gap = (curr.timestamp - prev.timestamp).total_seconds()
            color_changed = colors[i] != seg_color
            gap_exceeded = gap > self._gap_threshold_seconds

            if color_changed or gap_exceeded:
                segments.append((seg_records, seg_color))
                seg_records = [curr]
                seg_color = colors[i]
            else:
                seg_records.append(curr)

        segments.append((seg_records, seg_color))

        # Build the figure
        fig, ax = plt.subplots()

        colors_seen: dict[str, str] = {}  # color -> label

        for seg_recs, seg_col in segments:
            x = [r.timestamp for r in seg_recs]
            y = [r.capacity for r in seg_recs]
            ax.plot(x, y, "-", color=seg_col)

            # Determine label for legend
            if seg_col not in colors_seen:
                label = self._label_for_color(seg_col, seg_recs)
                colors_seen[seg_col] = label

        # X-axis formatting
        locator = mdates.AutoDateLocator()
        formatter = mdates.AutoDateFormatter(locator)
        ax.xaxis.set_major_locator(locator)
        ax.xaxis.set_major_formatter(formatter)
        fig.autofmt_xdate()

        # Y-axis
        ax.set_ylim(0, 100)
        ax.set_ylabel("Battery (%)")

        # Title
        ax.set_title("Battery Level Over Time")

        # Legend — only states that actually appear
        legend_handles = [
            mlines.Line2D([], [], color=color, label=label)
            for color, label in colors_seen.items()
        ]
        if legend_handles:
            ax.legend(handles=legend_handles)

        plt.tight_layout()
        plt.show()

    def _label_for_color(self, color: str, seg_recs: list[BatteryRecord]) -> str:
        cfg = self._config
        if color == cfg.color_low_battery:
            return "Low Battery"
        elif color == cfg.color_charging:
            # Distinguish Charging from Full if possible
            statuses = {r.status for r in seg_recs}
            if statuses == {"Full"}:
                return "Full"
            return "Charging"
        elif color == cfg.color_discharging:
            return "Discharging"
        else:
            return "Unknown/Other"
