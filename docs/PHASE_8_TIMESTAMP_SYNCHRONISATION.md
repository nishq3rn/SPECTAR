# PROJECT SPECTAR — SPEC-DOC-105
## Telemetry Timestamp Synchronisation and Clock Drift Management
**Document ID:** SPEC-DOC-105  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Time Synchronization & Temporal Alignment Architecture  
**Author:** Aerospace Telemetry Engineer & Signal-Processing Specialist

---

### 1. Executive Summary

Digital-twin numerical ODE integration requires strictly monotonic, well-behaved time intervals. In real-world aviation telemetry, however, incoming data streams regularly exhibit:
- Asynchronous sampling across different bus architectures (e.g., CAN, ARINC-429, RS-422).
- Packet jitter due to network serialization and wireless downlink buffers.
- Clock drift between vehicle avionics and ground station receivers.
- Out-of-order packet delivery across multi-path radio links.

`SPEC-DOC-105` defines the Project SPECTAR timestamp synchronization framework implemented in [telemetry/synchronisation/timestamp_manager.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/synchronisation/timestamp_manager.py) and [telemetry/synchronisation/ordering.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/synchronisation/ordering.py).

---

### 2. UTC Epoch Normalization

Incoming timestamps may be formatted as:
- Fractional Unix epoch seconds (e.g., `1700000000.125`).
- ISO-8601 UTC strings (e.g., `"2023-11-14T22:13:20.125Z"`).
- Elapsed mission time from takeoff (e.g., `124.50`).

The `TimestampManager` translates all representations into standard floating-point seconds in UTC. If timezone data is omitted from string inputs, UTC is assumed by default to maintain consistent time domains.

---

### 3. Time Step Calculation and Anomaly Management

Given current timestamp $t_k$ and previous timestamp $t_{k-1}$, the raw time interval is:
$$\Delta t_{\text{raw}} = t_k - t_{k-1}$$

The `TimestampManager` categorizes and handles intervals according to the following decision logic:

| Condition | Interval Range | Handling Strategy | Status Flag |
| :--- | :---: | :--- | :--- |
| **Initial Step** | First packet ($t_{k-1} = \text{None}$) | Return nominal initial step ($\Delta t = 0.05\,\text{s}$). | `INITIAL_STEP` |
| **Nominal Step** | $0.001\,\text{s} \le \Delta t \le 300.0\,\text{s}$ | Pass through exact $\Delta t$ directly to physics integrator. | `NOMINAL_STEP` |
| **Sub-Millisecond Jitter** | $-0.05\,\text{s} \le \Delta t < 0.001\,\text{s}$ | Clamp interval to $\Delta t = 0.001\,\text{s}$ to prevent zero-division. | `JITTER_CLAMPED` |
| **Severe Time Reversal** | $\Delta t < -0.05\,\text{s}$ | **Reject frame.** Stale packet discarded; emit warning event. | `TIME_REVERSAL_REJECTED` |
| **Telemetry Gap** | $\Delta t > 300.0\,\text{s}$ | Clamp to safe integration maximum ($\Delta t = 0.50\,\text{s}$). | `LARGE_TIME_GAP_CLAMPED` |

---

### 4. Packet Reordering Buffer

To resolve packet re-ordering induced by network transmission jitter without discarding valid out-of-order data, a priority-queue buffer is implemented:
- **Component:** [telemetry/synchronisation/ordering.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/synchronisation/ordering.py)
- **Structure:** Min-heap indexed by observation timestamp $t_k$.
- **Capacity:** Bounded to 20 packets (maximum permitted lateness $\tau_{\text{late}} = 0.50\,\text{s}$).
- Packets arriving within the allowable lateness horizon are inserted into the heap and emitted in monotonic chronological order.
- Packets older than the already committed state horizon ($t_k < t_{\text{emitted}} - \tau_{\text{late}}$) are discarded with a logged diagnostic event.
