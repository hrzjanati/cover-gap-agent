from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from covergap.app import SAMPLE, create_app
from covergap.cases.infrastructure.store import Store


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(Store(str(tmp_path / "t.db"))))


def test_report_needs_every_finding_reviewed_and_a_fresh_sign_off(client):
    case = client.post("/api/sample").json()
    url = f"/api/cases/{case['id']}"
    assert client.get(f"{url}/report.md").status_code == 409
    assert client.post(f"{url}/approve").status_code == 409
    findings = case["analysis"]["findings"]
    for f in findings:
        decision = "rejected" if f["id"] == "R2" else "accepted"
        body = {"decision": decision, "broker_note": ""}
        assert client.patch(f"{url}/findings/{f['id']}", json=body).status_code == 200
    assert client.post(f"{url}/approve").status_code == 200
    report = client.get(f"{url}/report.md").text
    assert findings[0]["title"] in report
    assert findings[1]["title"] not in report
    client.patch(f"{url}/findings/R1", json={"decision": "accepted", "broker_note": "Call them"})
    assert client.get(f"{url}/report.md").status_code == 409


def test_two_reviews_at_once_are_both_kept(client):
    case = client.post("/api/sample").json()
    url = f"/api/cases/{case['id']}"
    findings = [f["id"] for f in case["analysis"]["findings"]]

    def accept(finding_id):
        body = {"decision": "accepted", "broker_note": finding_id}
        return client.patch(f"{url}/findings/{finding_id}", json=body).status_code

    with ThreadPoolExecutor(len(findings)) as pool:
        for _ in range(10):
            assert set(pool.map(accept, findings)) == {200}
            saved = client.get(url).json()["analysis"]["findings"]
            assert [f["broker_note"] for f in saved] == findings
            for f in findings:
                client.patch(f"{url}/findings/{f}", json={"decision": "pending"})


def test_bad_upload_and_unknown_case(client):
    files = {"files": ("x.pdf", b"nope", "application/pdf")}
    assert client.post("/api/cases", data={"company": "A"}, files=files).status_code == 422
    reply = client.get("/api/cases/none")
    assert (reply.status_code, reply.json()["code"]) == (404, "case_not_found")


def test_an_unexpected_failure_is_reported_without_details(tmp_path):
    def broken():
        raise RuntimeError("secret detail")

    client = TestClient(create_app(Store(str(tmp_path / "t.db")), broken))
    pdf = (SAMPLE / "hse-report.pdf").read_bytes()
    files = {"files": ("hse-report.pdf", pdf, "application/pdf")}
    reply = client.post("/api/cases", data={"company": "A"}, files=files)
    assert (reply.status_code, reply.json()["code"]) == (500, "analysis_failed")
    assert client.get("/api/progress").json()["error"] == reply.json()
    assert client.post("/api/cases", data={"company": "  "}, files=files).status_code == 422


def test_delete(client):
    case_id = client.post("/api/sample").json()["id"]
    assert client.delete(f"/api/cases/{case_id}").status_code == 204
    assert client.get("/api/cases").json() == []


def test_missing_credentials_give_a_clear_error(client, monkeypatch, tmp_path):
    for name in (
        "AVALAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "ANTHROPIC_PROFILE",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    pdf = (SAMPLE / "hse-report.pdf").read_bytes()
    files = {"files": ("hse-report.pdf", pdf, "application/pdf")}
    response = client.post("/api/cases", data={"company": "A"}, files=files)
    assert response.status_code == 502
    assert "credentials" in response.json()["detail"]
    progress = client.get("/api/progress").json()
    assert progress["running"] is False
    assert "credentials" in progress["error"]["detail"]


def test_real_run_opens_without_a_key_and_links_to_the_source(client):
    case = client.post("/api/sample/real").json()
    document = case["documents"][0]
    assert document["source_url"].startswith("https://")
    assert document["pages"] == []
    assert all(f["decision"] == "pending" for f in case["analysis"]["findings"])
    assert client.post("/api/sample/real").json()["id"] != case["id"]
