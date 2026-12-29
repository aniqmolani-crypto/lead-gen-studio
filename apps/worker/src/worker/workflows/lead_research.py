from datetime import timedelta

import mistralai.workflows as workflows
from leads.schemas import LeadResearchResult, ResearchInput, ResearchResult, WebsiteStatus


@workflows.activity(
    name="lead-research",
    start_to_close_timeout=timedelta(minutes=15),
    retry_policy_max_attempts=1,
)
async def research_and_store_leads(params: ResearchInput) -> ResearchResult:
    with workflows.workflow.unsafe.imports_passed_through():
        from agent.main import agent
        from db.accessors import leads as lead_store

    countries = ", ".join(params.countries) if params.countries else "all countries"
    prompt = (
        f"Find up to {params.batch_size} verified businesses in {countries} that do not have an "
        "official website. Follow the lead research rules and return only the requested structured "
        "lead list."
    )
    turn = await agent.run(prompt, output_type=LeadResearchResult)
    output = getattr(turn, "output", None)
    if not isinstance(output, LeadResearchResult):
        raise workflows.WorkflowError("lead_research_invalid_output", non_retryable=True)

    saved = 0
    duplicates = 0
    for item in output.leads[: params.batch_size]:
        if item.website_status == WebsiteStatus.HAS_WEBSITE:
            continue
        created, _ = await lead_store.upsert_lead(item)
        if created:
            saved += 1
        else:
            duplicates += 1
    total = await lead_store.count_leads()
    return ResearchResult(saved=saved, duplicates=duplicates, total_leads=total)


@workflows.workflow.define(name="lead_research", execution_timeout=timedelta(minutes=30))
class LeadResearchWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, params: ResearchInput) -> ResearchResult:
        return await research_and_store_leads(params)
