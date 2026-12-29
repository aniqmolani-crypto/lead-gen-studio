from datetime import UTC, datetime
from uuid import uuid4

import pytest
from api.routers.api.v1 import require_caller
from db.accessors import leads as lead_store
from db.models.lead import Lead
from fastapi.testclient import TestClient

from conftest import build_app


def _lead() -> Lead:
    now = datetime.now(UTC)
    return Lead(
        id=uuid4(),
        dedupe_key="test cafe",
        business_name="Test Cafe",
        email="hello@example.com",
        created_at=now,
        updated_at=now,
    )


@pytest.fixture
def client() -> TestClient:
    app = build_app()
    app.dependency_overrides[require_caller] = lambda: None
    return TestClient(app)


def test_list_leads(monkeypatch: pytest.MonkeyPatch, client: TestClient) -> None:
    lead = _lead()

    async def fake_list(**kwargs):
        return [lead], 1

    monkeypatch.setattr(lead_store, "list_leads", fake_list)
    response = client.get("/api/v1/leads")
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["business_name"] == "Test Cafe"


def test_update_lead(monkeypatch: pytest.MonkeyPatch, client: TestClient) -> None:
    lead = _lead()

    async def fake_update(lead_id, changes):
        lead.response_status = changes.response_status.value
        return lead

    monkeypatch.setattr(lead_store, "update_lead", fake_update)
    response = client.patch(
        f"/api/v1/leads/{lead.id}", json={"response_status": "interested"}
    )
    assert response.status_code == 200
    assert response.json()["response_status"] == "interested"


def test_suppress_lead(monkeypatch: pytest.MonkeyPatch, client: TestClient) -> None:
    async def fake_suppress(email: str) -> int:
        assert email == "hello@example.com"
        return 1

    monkeypatch.setattr(lead_store, "suppress_email", fake_suppress)
    response = client.post(
        "/api/v1/leads/suppress", json={"email": "hello@example.com"}
    )
    assert response.status_code == 200
    assert response.json() == {"updated": 1}


def test_lead_routes_require_gateway_caller() -> None:
    client = TestClient(build_app())
    assert client.get("/api/v1/leads").status_code == 401
