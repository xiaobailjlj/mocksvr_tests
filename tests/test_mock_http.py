import pytest


@pytest.fixture(autouse=False)
def rule_stub(mgmt, mock_http):
    """Stub with a query-param rule and a body rule."""
    payload = {
        "url": "/test/mock-http",
        "response_code": "200",
        "response_header": {"Content-Type": "application/json"},
        "response_body": '{"matched": "default"}',
        "owner": "pytest",
        "rules": [
            {
                "match_type": 1,
                "match_rule": "id=99",
                "response_code": "404",
                "response_header": {"Content-Type": "application/json"},
                "response_body": '{"matched": "query-param-rule"}',
                "delay_time": 0,
                "description": "query param match",
            },
            {
                "match_type": 2,
                "match_rule": '{"trigger": "body"}',
                "response_code": "202",
                "response_header": {"Content-Type": "application/json"},
                "response_body": '{"matched": "body-rule"}',
                "delay_time": 0,
                "description": "body match",
            },
        ],
    }
    resp = mgmt.post("/v1/url/new", json=payload)
    assert resp.status_code == 200
    print(resp.json())

    resp = mgmt.get("/v1/url/query/all", params={"keyword": "/test/mock-http", "page": 1, "page_size": 5})
    stub_id = resp.json()["mock_urls"][0]["id"]

    yield stub_id

    mgmt.delete("/v1/url/delete", params={"url_id": stub_id})


@pytest.mark.smoke
def test_default_response(rule_stub, mock_http):
    resp = mock_http.get("/test/mock-http")
    assert resp.status_code == 200
    assert resp.json()["matched"] == "default"


@pytest.mark.regression
def test_query_param_rule_matches(rule_stub, mock_http):
    resp = mock_http.get("/test/mock-http", params={"id": "99"})
    assert resp.status_code == 404
    assert resp.json()["matched"] == "query-param-rule"


@pytest.mark.regression
def test_query_param_rule_no_match_falls_through(rule_stub, mock_http):
    resp = mock_http.get("/test/mock-http", params={"id": "1"})
    assert resp.status_code == 200
    assert resp.json()["matched"] == "default"


@pytest.mark.regression
def test_body_rule_matches(rule_stub, mock_http):
    resp = mock_http.post("/test/mock-http", content='{"trigger": "body"}')
    assert resp.status_code == 202
    assert resp.json()["matched"] == "body-rule"


@pytest.mark.regression
def test_body_rule_no_match_falls_through(rule_stub, mock_http):
    resp = mock_http.post("/test/mock-http", content='{"something": "else"}')
    assert resp.status_code == 200
    assert resp.json()["matched"] == "default"


@pytest.mark.regression
def test_unknown_url_returns_error(mock_http):
    resp = mock_http.get("/test/does-not-exist")
    assert resp.status_code == 500


@pytest.mark.regression
def test_response_headers_set(rule_stub, mock_http):
    resp = mock_http.get("/test/mock-http")
    assert "application/json" in resp.headers.get("content-type", "")
