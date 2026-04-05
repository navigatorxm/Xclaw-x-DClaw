"""
DClaw Web Dashboard — Web-first, Visual-heavy, Productivity & Organizing.
FastAPI backend serving the dclaw_dashboard.html SPA.
Dr.DJ's Master Orchestrator control panel.
"""

from __future__ import annotations

import json
import logging
import os
import uuid
from pathlib import Path
from typing import TYPE_CHECKING

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

if TYPE_CHECKING:
    from XClaw.core.memory import Memory

logger = logging.getLogger(__name__)

_HTML_PATH = Path(__file__).parent / "dclaw_dashboard.html"


def _load_html() -> str:
    if _HTML_PATH.exists():
        return _HTML_PATH.read_text(encoding="utf-8")
    return "<h1>DClaw Dashboard — dclaw_dashboard.html not found</h1>"


def create_dclaw_app(
    xclaw_gateway=None,
    memory: "Memory | None" = None,
) -> FastAPI:
    """
    Create the DClaw FastAPI application.

    Args:
        xclaw_gateway: XClaw Gateway instance for delegation.
        memory: Shared Memory instance for task persistence.
    """
    app = FastAPI(title="DClaw", version="1.0.0", description="Master Orchestrator by Dr.DJ")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Dashboard ──────────────────────────────────────────────────────────
    @app.get("/", response_class=HTMLResponse)
    async def dashboard():
        return _load_html()

    # ── Delegate to XClaw ──────────────────────────────────────────────────
    @app.post("/delegate")
    async def delegate(request: Request):
        body       = await request.json()
        goal       = body.get("goal", "").strip()
        session_id = body.get("session_id", f"dclaw-{uuid.uuid4().hex[:8]}")

        if not goal:
            return {"response": "No goal provided.", "requires_approval": False}

        logger.info("[DClaw] Delegating: %s", goal[:80])

        if xclaw_gateway:
            try:
                from XClaw.core.gateway import Channel
                response = await xclaw_gateway.handle(goal, Channel.DCLAW, session_id)
                return {
                    "response":          response.text,
                    "requires_approval": response.requires_approval,
                }
            except Exception as exc:
                logger.error("[DClaw] XClaw delegation failed: %s", exc)
                return {
                    "response":          f"XClaw error: {exc}\n\nEnsure XClaw is running and API keys are set in .env",
                    "requires_approval": False,
                }
        else:
            # XClaw not connected — return informative message
            return {
                "response": (
                    f"Goal received: '{goal}'\n\n"
                    "XClaw gateway not connected. Start XClaw first:\n"
                    "  python -m XClaw.main --interface web\n\n"
                    "Then start DClaw:\n"
                    "  python -m DClaw.main"
                ),
                "requires_approval": False,
            }

    # ── API Status ─────────────────────────────────────────────────────────
    @app.get("/api/status")
    async def status():
        xclaw_connected = xclaw_gateway is not None
        providers = []
        if xclaw_gateway:
            try:
                providers = xclaw_gateway._handler.__self__._llm.available_providers()
            except Exception:
                pass
        return {
            "status":         "online",
            "xclaw_status":   "Connected" if xclaw_connected else "Disconnected",
            "xclaw_url":      os.getenv("XCLAW_URL", "http://localhost:8502"),
            "providers":      providers,
            "dclaw_version":  "1.0.0",
        }

    # ── Tasks API ──────────────────────────────────────────────────────────
    @app.get("/api/tasks")
    async def get_tasks():
        if memory:
            return {"tasks": memory.get_all_tasks()}
        return {"tasks": []}

    @app.post("/api/tasks")
    async def create_task(request: Request):
        body  = await request.json()
        title = body.get("title", "Untitled")
        if memory:
            task_id = memory.add_task("dclaw-global", title, body.get("priority", "medium"))
            return {"task_id": task_id, "status": "created"}
        return {"task_id": None, "status": "memory not available"}

    @app.patch("/api/tasks/{task_id}")
    async def update_task(task_id: str, request: Request):
        body   = await request.json()
        status = body.get("status", "todo")
        if memory:
            memory.update_task_status(task_id, status)
        return {"task_id": task_id, "status": status}

    # ── WebSocket (live updates) ───────────────────────────────────────────
    @app.websocket("/ws/{session_id}")
    async def websocket_endpoint(websocket: WebSocket, session_id: str):
        await websocket.accept()
        try:
            await websocket.send_json({
                "type":    "connected",
                "session": session_id,
                "message": "DClaw WebSocket connected",
            })
            while True:
                data = await websocket.receive_text()
                # Echo back for now; extend for real-time agent events
                await websocket.send_json({"type": "ack", "data": data})
        except WebSocketDisconnect:
            logger.debug("[DClaw WS] disconnected: %s", session_id)

    return app
