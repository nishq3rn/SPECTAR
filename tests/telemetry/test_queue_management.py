"""
PROJECT SPECTAR - Test Bounded Message Queue & Backpressure Policies
Verifies FIFO enqueue/dequeue, capacity bounds, DROP_OLDEST, and DROP_LATEST backpressure policies.
"""

import pytest
import time
from telemetry.streaming.message_queue import BoundedMessageQueue
from telemetry.streaming.backpressure import BackpressurePolicy
from telemetry.ingestion.message_parser import TelemetryMessage
from telemetry.events.event_manager import EventManager


def test_queue_fifo_behavior():
    queue = BoundedMessageQueue(capacity=10)
    m1 = TelemetryMessage(message_id="M1", source_id="S", source_mode="live", timestamp=1.0, payload={"rpm": 2000})
    m2 = TelemetryMessage(message_id="M2", source_id="S", source_mode="live", timestamp=2.0, payload={"rpm": 2100})

    assert queue.put(m1) is True
    assert queue.put(m2) is True
    assert queue.size() == 2

    out1 = queue.get(timeout_s=0.1)
    assert out1.message_id == "M1"
    out2 = queue.get(timeout_s=0.1)
    assert out2.message_id == "M2"
    assert queue.is_empty() is True


def test_backpressure_drop_oldest():
    queue = BoundedMessageQueue(capacity=2, policy=BackpressurePolicy.DROP_OLDEST)
    m1 = TelemetryMessage(message_id="M1", source_id="S", source_mode="live", timestamp=1.0, payload={"x": 1})
    m2 = TelemetryMessage(message_id="M2", source_id="S", source_mode="live", timestamp=2.0, payload={"x": 2})
    m3 = TelemetryMessage(message_id="M3", source_id="S", source_mode="live", timestamp=3.0, payload={"x": 3})

    assert queue.put(m1) is True
    assert queue.put(m2) is True
    # At capacity: putting m3 drops oldest (m1)
    assert queue.put(m3) is True
    assert queue.total_dropped == 1

    first = queue.get(timeout_s=0.1)
    assert first.message_id == "M2"
    second = queue.get(timeout_s=0.1)
    assert second.message_id == "M3"


def test_backpressure_drop_latest():
    queue = BoundedMessageQueue(capacity=2, policy=BackpressurePolicy.DROP_LATEST)
    m1 = TelemetryMessage(message_id="M1", source_id="S", source_mode="live", timestamp=1.0, payload={"x": 1})
    m2 = TelemetryMessage(message_id="M2", source_id="S", source_mode="live", timestamp=2.0, payload={"x": 2})
    m3 = TelemetryMessage(message_id="M3", source_id="S", source_mode="live", timestamp=3.0, payload={"x": 3})

    assert queue.put(m1) is True
    assert queue.put(m2) is True
    # At capacity: m3 rejected/dropped
    assert queue.put(m3) is False
    assert queue.total_dropped == 1

    first = queue.get(timeout_s=0.1)
    assert first.message_id == "M1"
    second = queue.get(timeout_s=0.1)
    assert second.message_id == "M2"


def test_queue_timeout_when_empty():
    queue = BoundedMessageQueue(capacity=5)
    start_t = time.time()
    msg = queue.get(timeout_s=0.05)
    elapsed = time.time() - start_t
    assert msg is None
    assert elapsed >= 0.04
