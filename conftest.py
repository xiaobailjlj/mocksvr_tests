import os
import pytest
import httpx


MANAGEMENT_BASE = os.getenv("MANAGEMENT_URL", "http://localhost:7001")
MOCK_HTTP_BASE = os.getenv("MOCK_HTTP_URL", "http://localhost:7002")


@pytest.fixture(scope="session")
def mgmt() -> httpx.Client:
    with httpx.Client(base_url=MANAGEMENT_BASE, timeout=10) as client:
        yield client


@pytest.fixture(scope="session")
def mock_http() -> httpx.Client:
    with httpx.Client(base_url=MOCK_HTTP_BASE, timeout=10) as client:
        yield client


@pytest.fixture
def registered_stub(mgmt, mock_http):
    """Create a stub, yield its id, then delete it."""
    payload = {
        "url": "/test/fixture",
        "response_code": "200",
        "response_header": {"Content-Type": "application/json"},
        "response_body": '{"fixture": true}',
        "owner": "pytest",
        "description": "fixture stub",
    }
    resp = mgmt.post("/v1/url/new", json=payload)
    assert resp.status_code == 200

    # fetch id
    resp = mgmt.get("/v1/url/query/all", params={"keyword": "/test/fixture", "page": 1, "page_size": 5})
    stub_id = resp.json()["mock_urls"][0]["id"]

    yield stub_id, payload

    mgmt.delete("/v1/url/delete", params={"url_id": stub_id})
