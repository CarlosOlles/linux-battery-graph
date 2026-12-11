# Battery Monitoring Tool - Project Specification

## 1. Overview

This project consists of a lightweight battery monitoring system for Linux environments, divided into two main components:

1. **Data Collector**  
   Periodically collects battery status and stores it locally.

2. **Data Visualizer**  
   Displays battery usage over a defined time window (default: last 24 hours) in a clear graphical format.

Additionally, the system includes automatic data retention management.

---

## 2. Objectives

- Track battery status over time with minimal system overhead  
- Provide a clear and intuitive visualization of battery usage patterns  
- Maintain a rolling dataset with automatic cleanup  
- Ensure simplicity, portability, and low dependency footprint  

---

## 3. System Architecture

### 3.1 Components

#### A. Data Collector
- Runs continuously (manual execution initially)
- Collects battery data every 60 seconds
- Stores data in structured files

#### B. Data Visualizer
- Reads stored data
- Displays last N hours (default: 24h)
- Generates a graphical representation

#### C. Data Retention Manager
- Automatically deletes data older than 7 days

---

## 4. Data Collection

### 4.1 Source
Battery data will be read from:

```
/sys/class/power_supply/BAT0/
```

### 4.2 Collected Fields
- Timestamp (ISO format)
- Battery status:
  - Charging
  - Discharging
  - Full
  - Unknown (fallback)
- Battery percentage (integer)

### 4.3 Sampling Frequency
- Every 60 seconds

### 4.4 Storage Format

- Format: CSV
- One file per day

#### Example:

```
timestamp,status,capacity
2026-03-18 09:20:00,Charging,96
2026-03-18 09:21:00,Discharging,95
```

### 4.5 Storage Location

```
~/battery_logs/YYYY-MM-DD.csv
```

---

## 5. Data Retention

- Automatically delete files older than **7 days**
- Cleanup executed:
  - At collector startup OR
  - Periodically (optional improvement)

---

## 6. Data Visualization

### 6.1 Time Window
- Default: last 24 hours
- Future: configurable (e.g. 6h, 12h, 48h, custom)

### 6.2 Graph Requirements

#### X-axis:
- Time

#### Y-axis:
- Battery percentage (0 to 100)

---

## 7. Visual Design

### 7.1 Color Coding (Initial Proposal)

- 🟢 **Green** → Charging
- 🟡 **Yellow** → Discharging
- 🔴 **Red** → Battery below 30%

### 7.2 Notes
- Color scheme should be **configurable**
- Priority rule:
  - If battery < 30% → Red (overrides other states)
- Consider smooth transitions or segmented coloring

---

## 8. Output Options

Initial version:
- Local graphical output (e.g. matplotlib, gnuplot, or similar)

Future possibilities:
- Web UI (lightweight dashboard)
- Export to PNG
- Real-time view

---

## 9. Non-Functional Requirements

- Minimal CPU and memory usage
- No heavy dependencies
- Compatible with most Linux distributions
- Fault tolerant:
  - Missing data should not break visualization
  - Graceful handling of gaps

---

## 10. Future Enhancements

- Configurable sampling interval
- Notifications:
  - Low battery alerts
  - Charging anomalies
- Battery health tracking
- Detection of usage patterns
- Integration with systemd service
- Multi-battery support
- Export to external tools (Grafana, etc.)

---

## 11. Execution Model (Initial Phase)

- Data collector executed manually via script
- Visualizer executed on demand

---

## 12. Open Design Decisions

- Visualization tool:
  - matplotlib vs gnuplot vs web-based
- Color palette refinement
- Data aggregation method for large datasets
- UI vs CLI output

---

## Notes

- Simplicity is preferred over feature richness in the initial version  
- The system should be easy to extend and modular

