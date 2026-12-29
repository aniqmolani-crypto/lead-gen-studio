from types import SimpleNamespace
from uuid import uuid4

import pytest
from db.models.lead import Lead
from leads.schemas import DraftContent, EmailStatus
from worker.workflows.gmail_drafts import _draft_id_from_result, _process_gmail_draft


class FakeAgent:
    async def run(self, prompt: str, output_type):
        return SimpleNamespace(output=output_type(subject="A website for you", body="Hello"))


class FakeClient:
    async def call_tool(self, tool_name: str, arguments: dict):
        assert tool_name == "create_draft"
        assert arguments["to"] == ["hello@example.com"]
        return {"content": [{"type": "text", "text": '{"id":"draft-123"}'}]}


def test_draft_id_is_read_from_connector_result() -> None:
    result = {"content": [{"type": "text", "text": '{"draft":{"id":"draft-456"}}'}]}
    assert _draft_id_from_result(result) == "draft-456"


async def test_gmail_draft_is_recorded_after_creation(monkeypatch: pytest.MonkeyPatch) -> None:
    import agent.main
    from db.accessors import leads as lead_store

    lead = Lead(
        id=uuid4(),
        dedupe_key="test cafe",
        business_name="Test Cafe",
        email="hello@example.com",
    )
    monkeypatch.setattr(agent.main, "agent", FakeAgent())

    async def fake_get(lead_id):
        return lead

    async def fake_suppressed(email: str) -> bool:
        return False

    recorded = {}

    async def fake_record(lead_id, draft_id, content):
        recorded["lead_id"] = lead_id
        recorded["draft_id"] = draft_id
        recorded["content"] = content
        return lead

    monkeypatch.setattr(lead_store, "get_lead", fake_get)
    monkeypatch.setattr(lead_store, "is_email_suppressed", fake_suppressed)
    monkeypatch.setattr(lead_store, "record_gmail_draft", fake_record)

    result = await _process_gmail_draft(
        lead.id, "Sender", "Company", "hello@company.com", FakeClient()
    )
    assert result.status == EmailStatus.DRAFT_CREATED
    assert result.gmail_draft_id == "draft-123"
    assert recorded["draft_id"] == "draft-123"
    assert recorded["content"].subject == "A website for you"
