from types import SimpleNamespace

import pytest
from leads.schemas import ResearchInput
from worker.workflows.lead_research import research_and_store_leads


class FakeAgent:
    async def run(self, prompt: str, output_type):
        return SimpleNamespace(
            output=output_type(
                leads=[
                    {"business_name": "Cafe One"},
                    {"business_name": "Cafe Two"},
                ]
            )
        )


async def test_research_stores_and_counts_leads(monkeypatch: pytest.MonkeyPatch) -> None:
    import agent.main
    from db.accessors import leads as lead_store

    monkeypatch.setattr(agent.main, "agent", FakeAgent())

    async def fake_upsert(item):
        return item.business_name == "Cafe One", None

    async def fake_count() -> int:
        return 2

    monkeypatch.setattr(lead_store, "upsert_lead", fake_upsert)
    monkeypatch.setattr(lead_store, "count_leads", fake_count)

    result = await research_and_store_leads(ResearchInput(batch_size=2))
    assert result.saved == 1
    assert result.duplicates == 1
    assert result.total_leads == 2
