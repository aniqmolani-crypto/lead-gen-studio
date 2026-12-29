from uuid import uuid4

import pytest
from api.routers.api.v1 import require_caller
from api.routers.api.v1 import workflows as workflows_module
from fastapi.testclient import TestClient

from conftest import build_app


class FakeWorkflows:
    async def execute_workflow_async(self, **kwargs):
        return {"execution_id": "exec-research"}


class FakeClient:
    workflows = FakeWorkflows()


async def fake_get_client():
    return FakeClient()


@pytest.fixture
def client() -> TestClient:
    app = build_app()
    app.dependency_overrides[require_caller] = lambda: None
    return TestClient(app)


def test_start_research(monkeypatch: pytest.MonkeyPatch, client: TestClient) -> None:
    monkeypatch.setattr(workflows_module, "get_client", fake_get_client)
    response = client.post(
        "/api/v1/workflows/research", json={"batch_size": 5, "countries": []}
    )
    assert response.status_code == 200
    assert response.json()["execution_id"] == "exec-research"


def test_start_gmail_drafts(monkeypatch: pytest.MonkeyPatch, client: TestClient) -> None:
    async def fake_execute(client, workflow_identifier, input_data, connectors):
        assert workflow_identifier == "gmail_drafts"
        return {"id": "exec-drafts"}

    monkeypatch.setattr(workflows_module, "get_client", fake_get_client)
    monkeypatch.setattr(workflows_module, "execute_with_connector_auth_async", fake_execute)
    response = client.post(
        "/api/v1/workflows/gmail-drafts",
        json={
            "lead_ids": [str(uuid4())],
            "sender_name": "Sender",
            "company_name": "Company",
            "contact_info": "hello@company.com",
        },
    )
    assert response.status_code == 200
    assert response.json()["execution_id"] == "exec-drafts"
