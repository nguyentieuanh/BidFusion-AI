from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.agents.registry import get_agent, list_agents
from app.dependencies import CurrentUser

router = APIRouter()


class AgentInvokeRequest(BaseModel):
    input: dict[str, Any]
    config: dict[str, Any] | None = None


class AgentInvokeResponse(BaseModel):
    agent_name: str
    output: dict[str, Any]
    errors: list[str]


@router.get("/", summary="List available agents")
async def list_available_agents(current_user: CurrentUser) -> dict[str, list[str]]:
    return {"agents": list_agents()}


@router.post(
    "/{agent_name}/invoke",
    response_model=AgentInvokeResponse,
    summary="Invoke an agent by name",
)
async def invoke_agent(
    agent_name: str,
    request: AgentInvokeRequest,
    current_user: CurrentUser,
) -> AgentInvokeResponse:
    try:
        graph = get_agent(agent_name)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    compiled = graph.compile()

    try:
        result = await compiled.ainvoke(
            request.input,
            config=request.config or {},
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Agent execution failed: {e}",
        )

    errors = result.get("errors", []) if isinstance(result, dict) else []

    return AgentInvokeResponse(
        agent_name=agent_name,
        output=result if isinstance(result, dict) else {"result": result},
        errors=errors,
    )
