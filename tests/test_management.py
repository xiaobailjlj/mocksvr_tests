import pytest


@pytest.mark.smoke
def test_benchmark(mgmt):
    resp = mgmt.get("/benchmark")
    assert resp.status_code == 200
    assert resp.json()["status"] == "success"


class TestRegisterStub:
    @pytest.mark.smoke
    def test_register_new_stub(self, mgmt):
        payload = {
            "url": "/test/register",
            "response_code": "200",
            "response_header": {"Content-Type": "application/json"},
            "response_body": '{"ok": true}',
            "owner": "pytest",
            "description": "register test",
        }
        resp = mgmt.post("/v1/url/new", json=payload)
        assert resp.status_code == 200
        assert resp.json()["success"] is True

        # cleanup
        resp = mgmt.get("/v1/url/query/all", params={"keyword": "/test/register", "page": 1, "page_size": 5})
        stub_id = resp.json()["mock_urls"][0]["id"]
        mgmt.delete("/v1/url/delete", params={"url_id": stub_id})

    @pytest.mark.regression
    def test_register_stub_with_rule(self, mgmt):
        payload = {
            "url": "/test/with-rule",
            "response_code": "200",
            "response_header": {"Content-Type": "application/json"},
            "response_body": '{"default": true}',
            "owner": "pytest",
            "description": "stub with rule",
            "rules": [
                {
                    "match_type": 1,
                    "match_rule": "id=99",
                    "response_code": "404",
                    "response_header": {"Content-Type": "application/json"},
                    "response_body": '{"error": "not found"}',
                    "delay_time": 0,
                    "description": "missing resource",
                }
            ],
        }
        resp = mgmt.post("/v1/url/new", json=payload)
        assert resp.status_code == 200
        assert resp.json()["success"] is True

        # verify rule saved
        resp = mgmt.get("/v1/url/query/all", params={"keyword": "/test/with-rule", "page": 1, "page_size": 5})
        stub = resp.json()["mock_urls"][0]
        assert len(stub["rules"]) == 1
        assert stub["rules"][0]["match_rule"] == "id=99"

        mgmt.delete("/v1/url/delete", params={"url_id": stub["id"]})

    @pytest.mark.regression
    def test_register_rejects_url_without_leading_slash(self, mgmt):
        payload = {
            "url": "no-slash",
            "response_code": "200",
            "response_header": {"Content-Type": "application/json"},
            "response_body": "body",
            "owner": "pytest",
        }
        resp = mgmt.post("/v1/url/new", json=payload)
        assert resp.status_code != 200 or resp.json().get("success") is False

    @pytest.mark.regression
    def test_register_rejects_invalid_response_code(self, mgmt):
        payload = {
            "url": "/test/bad-code",
            "response_code": "999",
            "response_header": {"Content-Type": "application/json"},
            "response_body": "body",
            "owner": "pytest",
        }
        resp = mgmt.post("/v1/url/new", json=payload)
        assert resp.status_code != 200 or resp.json().get("success") is False


class TestQueryStub:
    @pytest.mark.smoke
    def test_query_all_returns_paginated(self, mgmt, registered_stub):
        resp = mgmt.get("/v1/url/query/all", params={"page": 1, "page_size": 10})
        assert resp.status_code == 200
        body = resp.json()
        assert "total" in body
        assert "mock_urls" in body
        assert isinstance(body["mock_urls"], list)

    @pytest.mark.regression
    def test_query_by_keyword(self, mgmt, registered_stub):
        resp = mgmt.get("/v1/url/query/all", params={"keyword": "/test/fixture", "page": 1, "page_size": 10})
        assert resp.status_code == 200
        urls = [u["url"] for u in resp.json()["mock_urls"]]
        assert "/test/fixture" in urls

    @pytest.mark.regression
    def test_query_rule_by_id(self, mgmt, registered_stub):
        stub_id, _ = registered_stub
        resp = mgmt.get("/v1/url/query/rule", params={"url_id": stub_id})
        assert resp.status_code == 200
        assert resp.json()["success"] is True


class TestDeleteStub:
    @pytest.mark.regression
    def test_delete_stub(self, mgmt):
        # register
        payload = {
            "url": "/test/to-delete",
            "response_code": "200",
            "response_header": {"Content-Type": "application/json"},
            "response_body": "{}",
            "owner": "pytest",
        }
        mgmt.post("/v1/url/new", json=payload)
        resp = mgmt.get("/v1/url/query/all", params={"keyword": "/test/to-delete", "page": 1, "page_size": 5})
        stub_id = resp.json()["mock_urls"][0]["id"]

        # delete
        resp = mgmt.delete("/v1/url/delete", params={"url_id": stub_id})
        assert resp.status_code == 200
        assert resp.json()["success"] is True

        # confirm gone from query results
        resp = mgmt.get("/v1/url/query/all", params={"keyword": "/test/to-delete", "page": 1, "page_size": 5})
        urls = [u["url"] for u in resp.json()["mock_urls"]]
        assert "/test/to-delete" not in urls
