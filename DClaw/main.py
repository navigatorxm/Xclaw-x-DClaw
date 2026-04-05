"""
DClaw v1.0 — Entry Point
Master Orchestrator by Dr.DJ

Usage:
    python -m DClaw.main                        # Web dashboard (default, port 8501)
    python -m DClaw.main --port 8501            # Custom port
    python -m DClaw.main --xclaw-url http://localhost:8502  # Connect to XClaw
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path


def _load_env() -> None:
    env_file = Path(".env")
    if not env_file.exists():
        return
    try:
        from dotenv import load_dotenv
        load_dotenv(env_file)
    except ImportError:
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, _, v = line.partition("=")
                os.environ.setdefault(k.strip(), v.strip())


def _setup_logging() -> None:
    Path("memory/logs").mkdir(parents=True, exist_ok=True)
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        level=getattr(logging, level, logging.INFO),
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("memory/logs/dclaw.log", encoding="utf-8"),
        ],
    )


def _try_connect_xclaw(xclaw_url: str):
    """
    Attempt to connect to XClaw gateway.
    Returns a lightweight HTTP-based gateway proxy if XClaw is running,
    or None if not available (DClaw runs in standalone mode).
    """
    try:
        import httpx
        resp = httpx.get(f"{xclaw_url}/api/status", timeout=3)
        if resp.status_code == 200:
            logging.getLogger(__name__).info("[DClaw] XClaw connected at %s", xclaw_url)
            return XClawProxy(xclaw_url)
    except Exception as exc:
        logging.getLogger(__name__).warning(
            "[DClaw] XClaw not reachable at %s (%s). Running standalone.", xclaw_url, exc
        )
    return None


class XClawProxy:
    """
    Lightweight proxy that delegates tasks to XClaw via HTTP.
    Used when DClaw and XClaw run as separate processes.
    """

    def __init__(self, base_url: str) -> None:
        self._base_url = base_url.rstrip("/")

    async def handle(self, text: str, channel, session_id: str):
        import httpx
        from dataclasses import dataclass

        @dataclass
        class _Resp:
            text: str
            requires_approval: bool = False

        try:
            async with httpx.AsyncClient(timeout=120) as client:
                resp = await client.post(
                    f"{self._base_url}/chat",
                    json={"text": text, "session_id": session_id},
                )
                data = resp.json()
                return _Resp(
                    text=data.get("response", ""),
                    requires_approval=data.get("requires_approval", False),
                )
        except Exception as exc:
            return _Resp(text=f"XClaw proxy error: {exc}")


def main() -> None:
    _load_env()
    _setup_logging()
    log = logging.getLogger(__name__)

    parser = argparse.ArgumentParser(description="DClaw v1.0 — Master Orchestrator")
    parser.add_argument("--host",      default="0.0.0.0")
    parser.add_argument("--port",      type=int, default=int(os.getenv("DCLAW_PORT", "8501")))
    parser.add_argument("--xclaw-url", default=os.getenv("XCLAW_URL", "http://localhost:8502"))
    args = parser.parse_args()

    # ── Memory ─────────────────────────────────────────────────────────────
    try:
        from XClaw.core.memory import Memory
        memory = Memory(db_path="memory/dclaw.db", context_path="memory/dclaw_context.md")
        log.info("[DClaw] Memory initialized")
    except Exception as exc:
        log.warning("[DClaw] Memory unavailable: %s", exc)
        memory = None

    # ── Connect to XClaw ───────────────────────────────────────────────────
    xclaw_gateway = _try_connect_xclaw(args.xclaw_url)

    # ── Build FastAPI app ──────────────────────────────────────────────────
    from DClaw.interface.web_app import create_dclaw_app
    app = create_dclaw_app(xclaw_gateway=xclaw_gateway, memory=memory)

    # ── Launch ─────────────────────────────────────────────────────────────
    try:
        import uvicorn
    except ImportError:
        print("uvicorn not installed. Run: pip install uvicorn")
        sys.exit(1)

    xclaw_status = f"Connected ({args.xclaw_url})" if xclaw_gateway else f"Standalone (XClaw at {args.xclaw_url} not reachable)"

    print()
    print("  +==============================================+")
    print("  |   DClaw v1.0 -- Master Orchestrator         |")
    print("  |   Dr.DJ Admin Dashboard                      |")
    print("  +==============================================+")
    print(f"  Dashboard : http://{args.host}:{args.port}")
    print(f"  XClaw     : {xclaw_status}")
    print(f"  Memory    : {'memory/dclaw.db' if memory else 'unavailable'}")
    print()

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
