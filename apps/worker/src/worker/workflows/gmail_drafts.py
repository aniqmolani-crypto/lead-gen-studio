import json
from datetime import timedelta
from uuid import UUID

import mistralai.workflows as workflows
from leads.schemas import DraftContent, DraftInput, DraftResult, DraftsResult, EmailStatus
from mistralai.workflows import Depends
from mistralai.workflows.plugins.mistralai.connectors import (
    ConnectorClient,
    connector,
    uses_connectors,
)

gmail = connector("gmail")


def _draft_id_from_result(result) -> str | None:
    if not isinstance(result, dict):
        return None
    content = result.get("content")
    if isinstance(content, list) and content:
        first = content[0]
        if isinstance(first, dict) and isinstance(first.get("text"), str):
            try:
                parsed = json.loads(first["text"])
            except json.JSONDecodeError:
                parsed = None
            if isinstance(parsed, dict):
                if isinstance(parsed.get("id"), str):
                    return parsed["id"]
                draft = parsed.get("draft")
                if isinstance(draft, dict) and isinstance(draft.get("id"), str):
                    return draft["id"]
    if isinstance(result.get("id"), str):
        return result["id"]
    return None


async def _process_gmail_draft(
    lead_id: UUID,
    sender_name: str,
    company_name: str,
    contact_info: str,
    client: ConnectorClient,
) -> DraftResult:
    with workflows.workflow.unsafe.imports_passed_through():
        from agent.main import agent
        from db.accessors import leads as lead_store

    lead = await lead_store.get_lead(lead_id)
    if lead is None:
        return DraftResult(lead_id=lead_id, status=EmailStatus.FAILED, reason="Lead not found")
    if not lead.email:
        return DraftResult(lead_id=lead_id, status=EmailStatus.SKIPPED, reason="No public email")
    if await lead_store.is_email_suppressed(lead.email):
        return DraftResult(lead_id=lead_id, status=EmailStatus.SKIPPED, reason="Suppressed")
    if lead.website_status == "has_website":
        return DraftResult(lead_id=lead_id, status=EmailStatus.SKIPPED, reason="Has official website")
    if lead.gmail_draft_id or lead.email_status in {"draft_created", "sent"}:
        return DraftResult(lead_id=lead_id, status=EmailStatus.SKIPPED, reason="Already contacted")

    prompt = (
        f"Write a personalized website development offer email for {lead.business_name}. "
        f"Category: {lead.category or 'Not Found'}. Location: {lead.city or 'Not Found'}, "
        f"{lead.country or 'Not Found'}. Use only these facts and do not invent details. "
        f"Sender: {sender_name}. Company: {company_name}. Contact: {contact_info}. "
        "Return only the requested subject and body. Do not send the email."
    )
    turn = await agent.run(prompt, output_type=DraftContent)
    content = getattr(turn, "output", None)
    if not isinstance(content, DraftContent):
        return DraftResult(lead_id=lead_id, status=EmailStatus.FAILED, reason="Draft generation failed")

    try:
        result = await client.call_tool(
            tool_name="create_draft",
            arguments={"to": [lead.email], "subject": content.subject, "body": content.body},
        )
    except Exception:
        return DraftResult(lead_id=lead_id, status=EmailStatus.FAILED, reason="Gmail draft creation failed")

    draft_id = _draft_id_from_result(result)
    if draft_id is None:
        return DraftResult(lead_id=lead_id, status=EmailStatus.FAILED, reason="Gmail response missing draft id")
    await lead_store.record_gmail_draft(lead_id, draft_id, content)
    return DraftResult(lead_id=lead_id, status=EmailStatus.DRAFT_CREATED, gmail_draft_id=draft_id)


@workflows.activity(
    name="gmail-draft",
    start_to_close_timeout=timedelta(minutes=5),
    retry_policy_max_attempts=1,
)
async def process_gmail_draft(
    lead_id: UUID,
    sender_name: str,
    company_name: str,
    contact_info: str,
    client: ConnectorClient = Depends(gmail),
) -> DraftResult:
    return await _process_gmail_draft(lead_id, sender_name, company_name, contact_info, client)


@workflows.workflow.define(name="gmail_drafts", on_behalf_of=True, execution_timeout=timedelta(minutes=30))
@uses_connectors(gmail)
class GmailDraftsWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, params: DraftInput) -> DraftsResult:
        drafts = []
        for lead_id in params.lead_ids:
            drafts.append(
                await process_gmail_draft(
                    lead_id,
                    params.sender_name,
                    params.company_name,
                    params.contact_info,
                )
            )
        return DraftsResult(drafts=drafts)
