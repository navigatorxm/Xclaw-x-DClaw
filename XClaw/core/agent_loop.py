"""
XClaw AgentLoop — ReAct (Reason + Act) execution engine.

Implements:
  1. LLM reasons about the intent
  2. LLM calls tools (parallel execution)
  3. Tool results fed back to LLM
  4. Repeat until done or max_iterations reached
  5. Context compression to keep context manageable
  6. Smart tier routing based on intent complexity
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Awaitable, Callable

if TYPE_CHECKING:
    from XClaw.brain.llm_router import LLMRouter
    from XClaw.core.memory import Memory
    from XClaw.core.tool_registry import ToolRegistry

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[str, dict], Awaitable[None]]

_MAX_ITERATIONS            = 20
_CONTEXT_COMPRESS_THRESHOLD = 12
_MAX_TOOL_RESULT_CHARS     = 3000
_DATE_PLACEHOLDER          = "{date}"

_SYSTEM_SUFFIX = """
You have access to real tools including Kali Linux tools, web crawlers, IoT bridges, and data APIs.
Use them to gather live information. Think step by step.
When you have a complete answer, respond with your final synthesis — do NOT call any more tools.
"""


class AgentLoop:
    """
    ReAct agent loop with parallel tool calling and context compression.

    Terminates when:
      - LLM responds without tool calls (finish_reason="stop")
      - max_iterations reached (forces final synthesis)
      - Unrecoverable error occurs
    """

    def __init__(
        self,
        llm: "LLMRouter",
        tools: "ToolRegistry",
        memory: "Memory",
        progress_hub=None,
        max_iterations: int = _MAX_ITERATIONS,
    ) -> None:
        self._llm      = llm
        self._tools    = tools
        self._memory   = memory
        self._hub      = progress_hub
        self._max_iter = max_iterations

    async def run(self, intent: str, session_id: str) -> str:
        """Execute intent through the ReAct loop. Returns final text response."""
        try:
            result = await self._loop(intent, session_id)
        except Exception as exc:
            logger.exception("[loop] unhandled error in session %s", session_id)
            return f"XClaw encountered an error: {exc}"

        self._memory.add_message(session_id, "xclaw", result[:600])
        self._memory.save_execution(session_id, intent[:120], [result])
        return result

    async def _loop(self, intent: str, session_id: str) -> str:
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        system   = self._llm._system_prompt.replace(_DATE_PLACEHOLDER, date_str) + _SYSTEM_SUFFIX
        history  = self._memory.get_recent_messages(session_id, limit=6)

        messages: list[dict] = [{"role": "system", "content": system}]
        for msg in history:
            role = "user" if msg["role"] == "user" else "assistant"
            messages.append({"role": role, "content": msg["content"]})
        messages.append({"role": "user", "content": intent})

        tools_schema = self._tools.as_openai_tools()
        iteration    = 0

        # Auto-select routing tier from intent complexity
        try:
            from XClaw.brain.llm_router import _classify_tier, STANDARD
            routing_cfg = getattr(self._llm, "_routing_cfg", {})
            intent_tier = _classify_tier(intent, routing_cfg)
            if intent_tier == "cheap":
                intent_tier = STANDARD  # tool-heavy agents need at least standard
        except Exception:
            intent_tier = "standard"

        logger.info("[loop:%s] routing tier: %s", session_id[:8], intent_tier)
        await self._emit(session_id, {"type": "agent_start", "intent": intent, "tier": intent_tier})

        while iteration < self._max_iter:
            iteration += 1
            logger.info("[loop:%s] iteration %d/%d", session_id[:8], iteration, self._max_iter)

            # ── LLM call ──────────────────────────────────────────────
            try:
                response = await self._llm.complete_with_tools(
                    messages, tools=tools_schema, session_id=session_id, tier=intent_tier
                )
            except Exception as exc:
                logger.error("[loop] LLM call failed: %s", exc)
                return f"LLM failed after {iteration} iterations: {exc}"

            # ── No tool calls → done ──────────────────────────────────
            if not response.has_tool_calls:
                logger.info("[loop:%s] done at iteration %d", session_id[:8], iteration)
                await self._emit(session_id, {"type": "agent_done", "iterations": iteration})
                return response.text or "(no response)"

            # ── Execute tool calls in parallel ────────────────────────
            calls = response.tool_calls
            logger.info("[loop:%s] %d tool call(s): %s", session_id[:8], len(calls),
                        ", ".join(c.name for c in calls))

            await self._emit(session_id, {
                "type":      "tool_calls",
                "tools":     [c.name for c in calls],
                "iteration": iteration,
            })

            messages.append({
                "role":       "assistant",
                "content":    response.content,
                "tool_calls": [
                    {"id": c.id, "type": "function", "function": {"name": c.name, "arguments": c.arguments}}
                    for c in calls
                ],
            })

            tool_responses = await self._tools.call_many(calls, session_id=session_id)

            for tr in tool_responses:
                content = tr.content
                if len(content) > _MAX_TOOL_RESULT_CHARS:
                    content = content[:_MAX_TOOL_RESULT_CHARS] + f"\n[... truncated to {_MAX_TOOL_RESULT_CHARS} chars]"
                messages.append({
                    "role":         "tool",
                    "tool_call_id": tr.tool_call_id,
                    "content":      content,
                })
                await self._emit(session_id, {
                    "type":    "tool_done",
                    "tool":    tr.name,
                    "preview": content[:200],
                })

            # Compress context if growing too large
            if len(messages) > _CONTEXT_COMPRESS_THRESHOLD + 2:
                messages = await self._compress_context(messages, session_id)

        # ── Max iterations → force synthesis ──────────────────────────
        logger.warning("[loop:%s] max iterations (%d) reached, forcing synthesis", session_id[:8], self._max_iter)
        messages.append({
            "role":    "user",
            "content": "You have gathered enough information. Now provide your final, complete answer. Do not call any more tools.",
        })
        try:
            final = await self._llm.chat(messages, session_id=session_id)
            await self._emit(session_id, {"type": "agent_done", "iterations": iteration, "forced": True})
            return final
        except Exception as exc:
            return f"Reached {self._max_iter} iterations. Error in final synthesis: {exc}"

    async def _compress_context(self, messages: list[dict], session_id: str) -> list[dict]:
        """Summarise middle of conversation to keep context manageable."""
        system = [m for m in messages if m["role"] == "system"]
        tail   = messages[-4:]
        middle = messages[len(system):-4]
        if not middle:
            return messages
        middle_text = "\n".join(
            f"[{m['role']}]: {str(m.get('content', ''))[:300]}"
            for m in middle
        )
        try:
            summary = await self._llm.complete(
                f"Summarise these agent steps concisely (under 300 words):\n{middle_text}",
                session_id=session_id,
            )
        except Exception:
            summary = f"[{len(middle)} prior messages compressed]"
        logger.debug("[loop] compressed %d messages to 1 summary", len(middle))
        return system + [{"role": "user", "content": f"[Context summary:]\n{summary}"}] + tail

    async def _emit(self, session_id: str, event: dict) -> None:
        if self._hub:
            try:
                await self._hub.emit(session_id, event)
            except Exception:
                pass
