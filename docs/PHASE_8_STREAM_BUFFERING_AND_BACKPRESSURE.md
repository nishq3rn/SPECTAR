# PROJECT SPECTAR — SPEC-DOC-108
## Stream Buffering, Queue Management and Backpressure Policies
**Document ID:** SPEC-DOC-108  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Systems Architecture & Concurrency Specification  
**Author:** Real-Time Systems Architect & Backend Systems Engineer

---

### 1. Executive Summary

A real-time telemetry processing pipeline must operate reliably under variable network burst rates and intermittent compute spikes without unbounded memory growth or process crashes.

`SPEC-DOC-108` specifies the streaming buffer architecture implemented in [telemetry/streaming/message_queue.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/streaming/message_queue.py), [telemetry/streaming/backpressure.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/streaming/backpressure.py), and [telemetry/streaming/stream_processor.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/streaming/stream_processor.py).

Key architectural tenets:
- **Bounded In-Memory FIFO:** Memory allocation is strictly capped (default capacity = 5,000 messages).
- **Explicit Backpressure Policies:** Deterministic handling of queue overflow (`DROP_OLDEST`, `DROP_LATEST`, or `BLOCK`).
- **Telemetry Worker Decoupling:** Ingestion HTTP threads place messages on the queue and return immediately; a background consumer thread executes digital-twin updates and storage operations asynchronously.

---

### 2. Backpressure Policies and Selection Criteria

The `BackpressurePolicy` enum defines three operational strategies:

| Policy | Behavior on Full Queue | Best Used For | Aerospace Justification |
| :--- | :--- | :--- | :--- |
| **`DROP_OLDEST`** *(Default)* | Removes oldest message from front of queue; appends new message. | Live flight monitoring. | Operators prioritize current flight state over stale historical packets. |
| **`DROP_LATEST`** | Rejects incoming message immediately; preserves queue contents. | Batch data audit and compliance. | Prevents overwriting already queued verification records. |
| **`BLOCK`** | Pauses producer thread up to configurable timeout (`timeout_s`). | Replay and offline analysis. | Ensures zero data loss during high-speed dataset replaying. |

---

### 3. Queue Occupancy Monitoring and Warning Thresholds

The `BoundedMessageQueue` monitors occupancy ratio $\eta$:
$$\eta = \frac{N_{\text{queued}}}{N_{\text{capacity}}}$$

- **Warning Threshold ($\eta \ge 0.80$):** Emits `QUEUE_BACKPRESSURE_ACTIVE` event with severity `WARNING`.
- **Hysteresis Recovery ($\eta \le 0.50$):** Resets warning state to avoid alert flapping.
- **Eviction Tracking:** Total dropped packets (`total_dropped`) are counted and exposed through the `/api/v1/telemetry/status` endpoint.

---

### 4. Background Stream Processor Worker

The `StreamProcessor` worker runs in a dedicated daemon thread:
1. Performs non-blocking dequeuing with timeout ($0.2\,\text{s}$).
2. Dispatches dequeued messages to the registered callback (`TwinUpdateService.update_from_message`).
3. Tracks runtime processing metrics:
   - `processed_count`: Total packets successfully dispatched.
   - `error_count`: Exceptions caught and isolated.
   - `queue_depth`: Current unconsumed messages.
   - `dropped_count`: Dropped messages due to queue overflow.
4. Provides a synchronous `process_one_now()` method for deterministic step-by-step unit testing.
