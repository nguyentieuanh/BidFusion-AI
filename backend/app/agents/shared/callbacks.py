import logging
from typing import Any
from uuid import UUID

from langchain_core.callbacks import AsyncCallbackHandler

logger = logging.getLogger("bidfusion.agents")


class AgentExecutionCallback(AsyncCallbackHandler):
    def __init__(self, agent_name: str) -> None:
        self.agent_name = agent_name

    async def on_chain_start(
        self,
        serialized: dict[str, Any],
        inputs: dict[str, Any],
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        chain_name = serialized.get("name", "unknown")
        logger.info("[%s] Chain started: %s (run=%s)", self.agent_name, chain_name, run_id)

    async def on_chain_end(
        self,
        outputs: dict[str, Any],
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        logger.info("[%s] Chain ended (run=%s)", self.agent_name, run_id)

    async def on_chain_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        logger.error("[%s] Chain error (run=%s): %s", self.agent_name, run_id, error)

    async def on_llm_start(
        self,
        serialized: dict[str, Any],
        prompts: list[str],
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        model = serialized.get("kwargs", {}).get("model", "unknown")
        logger.info("[%s] LLM call started: model=%s (run=%s)", self.agent_name, model, run_id)

    async def on_llm_end(
        self,
        response: Any,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        logger.info("[%s] LLM call ended (run=%s)", self.agent_name, run_id)

    async def on_llm_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        logger.error("[%s] LLM error (run=%s): %s", self.agent_name, run_id, error)
