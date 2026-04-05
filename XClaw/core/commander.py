"""
XClaw Commander — routes requests to the AgentLoop or direct LLM response.
Handles human-in-loop approval for sensitive operations.
"""

from __future__ import annotations

import logging
import uuid
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from XClaw.brain.llm_router import LLMRouter
    from XClaw.core.agent_loop import AgentLoop
    from XClaw.core.gateway import Request, Response
    from XClaw.core.memory import Memory

logger = logging.getLogger(__name__)

# Keywords that trigger human-in-loop approval
_SENSITIVE_KEYWORDS = [
    "delete", "rm -rf", "format", "drop table", "shutdown",
    "exploit", "attack", "inject", "overwrite", "destroy",
]


class Commander:
    """
    Central command handler for XClaw.

    Routes:
      - Sensitive requests → human approval required
      - Complex requests   → AgentLoop (ReAct with tools)
      - Simple requests    → direct LLM completion
    """

    def __init__(
        self,
        llm: "LLMRouter",
        agent_loop: "AgentLoop",
        memory: "Memory",
    ) -> None:
        self._llm        = llm
        self._agent_loop = agent_loop
        self._memory     = memory

    async def handle(self, request: "Request") -> "Response":
        from XClaw.core.gateway import Response

        session_id = request.session_id
        text       = request.text.strip()

        logger.info("[commander] [%s] channel=%s text=%r", session_id[:8], request.channel, text[:80])

        # Log user message
        self._memory.add_message(session_id, "user", text)

        # Check for sensitive operations
        lower = text.lower()
        if any(kw in lower for kw in _SENSITIVE_KEYWORDS):
            logger.warning("[commander] sensitive operation detected: %r", text[:60])
            return Response(
                text=f"⚠️ Sensitive operation detected: '{text[:60]}...'\n"
                     f"This requires human approval. Please confirm via the admin dashboard.",
                requires_approval=True,
            )

        # Route to AgentLoop for tool-capable execution
        try:
            result = await self._agent_loop.run(text, session_id=session_id)
            return Response(text=result)
        except Exception as exc:
            logger.error("[commander] agent loop failed: %s", exc)
            # Fallback to direct LLM
            try:
                result = await self._llm.complete(text, session_id=session_id)
                return Response(text=result)
            except Exception as exc2:
                return Response(text=f"XClaw error: {exc2}. Check .env for API keys.")
