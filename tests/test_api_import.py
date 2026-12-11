"""Health, the access log, and the CSV import endpoints, without a database (the connection is a stub)."""
import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from carbonx.api import main

ROOT = Path(__file__).resolve().parents[1]
GOOD = ROOT.joinpath("data/templates/activity_template.csv").read_text(encoding="utf-8")


class StubConn:
    def execute(self, *_a, **_k):
        return [(1,), (2,)]          # facilities 1 and 2 exist


@pytest.fixture
def client():
    main.app.dependency_overrides[main.db] = lambda: StubConn()
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()


def test_health_says_503_when_the_database_is_unreachable(client, monkeypatch):
    monkeypatch.setattr(main, "URL", "postgresql://nobody:x@127.0.0.1:1/none")
    r = client.get("/health")
    assert r.status_code == 503 and "database unreachable" in r.json()["detail"]


def test_each_request_leaves_one_log_line_with_the_actor(client, caplog):
    with caplog.at_level(logging.INFO, logger="carbonx.access"):
        client.get("/api/activity-csv/template", headers={"X-Actor": "asha"})
    assert any("asha GET /api/activity-csv/template 200" in r.getMessage() for r in caplog.records)


def test_the_template_downloads_as_csv(client):
    r = client.get("/api/activity-csv/template")
    assert r.status_code == 200 and r.text.splitlines()[0].startswith("kind,facility_id,item")


def test_a_dry_run_checks_and_writes_nothing(client):
    r = client.post("/api/activity-csv?dry_run=true", content=GOOD).json()
    assert r["problems"] == [] and r["loaded"] == [] and r["rows"] == r["rows_after_split"] == 3


def test_a_row_across_31_march_counts_as_two_parts(client):
    csv = GOOD.splitlines()[0] + "\nactivity,1,grid_electricity,2025-03-15,2025-04-15,31000,kWh,,,,\n"
    r = client.post("/api/activity-csv?dry_run=true", content=csv).json()
    assert r["problems"] == [] and (r["rows"], r["rows_after_split"]) == (1, 2)


def test_bad_rows_and_unknown_facilities_are_reported_and_nothing_loads(client):
    bad = GOOD.splitlines()[0] + "\nactivity,1,grid_electricity,2025-04-01,2025-05-01,-5,kWh,,,,\n"
    r = client.post("/api/activity-csv?dry_run=false", content=bad).json()
    assert r["problems"][0]["line"] == 2 and r["loaded"] == []
    unknown = GOOD.splitlines()[0] + "\nactivity,99,grid_electricity,2025-04-01,2025-05-01,5,kWh,,,,\n"
    r = client.post("/api/activity-csv?dry_run=false", content=unknown).json()
    assert "no such facility" in r["problems"][0]["problems"][0] and r["loaded"] == []


def test_an_empty_or_binary_file_is_refused(client):
    assert client.post("/api/activity-csv", content=b"").status_code == 400
    assert client.post("/api/activity-csv", content=b"\xff\xfe\x00").status_code == 400
