"""
Project SPECTAR - Error Handling & Tracing Tests
=================================================
Validates structured error responses, correlation headers, and 404/422 responses.
"""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_correlation_id_is_propagated_in_headers(client: TestClient):
    """Verifies that X-Request-ID and X-Response-Time-Ms headers are injected on all responses."""
    custom_request_id = "test-flight-trace-9921"
    response = client.get("/health", headers={"X-Request-ID": custom_request_id})

    assert response.status_code == 200
    assert response.headers.get("X-Request-ID") == custom_request_id
    assert "X-Response-Time-Ms" in response.headers
    assert float(response.headers["X-Response-Time-Ms"]) >= 0.0


def test_not_found_returns_structured_api_error_schema(client: TestClient):
    """Verifies that non-existent routes return standardized ApiErrorResponse."""
    response = client.get("/api/v1/unknown_flight_route")
    assert response.status_code == 404
    data = response.json()

    assert "error" in data
    error = data["error"]
    assert error["category"] == "HTTP_ERROR"
    assert "Not Found" in error["message"]
    assert "request_id" in error
    assert "timestamp" in error
    assert error["is_recoverable"] is True
