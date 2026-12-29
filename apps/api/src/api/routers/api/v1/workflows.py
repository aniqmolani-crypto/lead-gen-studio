from mistralai.extra.workflows import execute_with_connector_auth_async
from mistralai.workflows.plugins.mistralai.connectors import connector
from mistralai_capabilities.workflows.client import get_client
from fastapi import APIRouter
from leads.schemas import DraftInput, ResearchInput, WorkflowStartResponse

router = APIRouter(tags=["workflows"])


def _execution_id(response) -> str:
    if isinstance(response, dict):
        value = response.get("execution_id") or response.get("id")
    else:
        value = getattr(response, "execution_id", None) or getattr(response, "id", None)
    if value is None:
        raise RuntimeError("Workflow execution response did not include an execution id")
    return str(value)


@router.post("/research", operation_id="start_lead_research", response_model=WorkflowStartResponse)
async def start_lead_research(params: ResearchInput) -> WorkflowStartResponse:
    client = await get_client()
    response = await client.workflows.execute_workflow_async(
        workflow_identifier="lead_research",
        input=params.model_dump(mode="json"),
        wait_for_result=False,
    )
    return WorkflowStartResponse(
        execution_id=_execution_id(response), workflow="lead_research", status="started"
    )


@router.post("/gmail-drafts", operation_id="start_gmail_drafts", response_model=WorkflowStartResponse)
async def start_gmail_drafts(params: DraftInput) -> WorkflowStartResponse:
    client = await get_client()
    response = await execute_with_connector_auth_async(
        client,
        "gmail_drafts",
        params.model_dump(mode="json"),
        connectors=[connector("gmail")],
    )
    return WorkflowStartResponse(
        execution_id=_execution_id(response), workflow="gmail_drafts", status="started"
    )
