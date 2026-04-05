"""
XClaw v1.0 — Entry Point
Data, Infra & Execution Layer by NEXUS-01

Usage:
    python -m XClaw.main                        # Web dashboard (default)
    python -m XClaw.main --interface cli        # Terminal CLI
    python -m XClaw.main --interface telegram   # Telegram bot
    python -m XClaw.main --interface all        # Web + Telegram + CLI
    python -m XClaw.main --port 8502            # Custom port
"""

from __future__ import annotations

import argparse
import asyncio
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
            logging.FileHandler("memory/logs/xclaw.log", encoding="utf-8"),
        ],
    )


def _build_xclaw():
    """Assemble the full XClaw stack."""
    from XClaw.brain.llm_router import LLMRouter
    from XClaw.core.agent_loop import AgentLoop
    from XClaw.core.commander import Commander
    from XClaw.core.gateway import Gateway
    from XClaw.core.memory import Memory
    from XClaw.core.tool_registry import ToolRegistry
    from XClaw.agents.tools import register_all_tools

    # ── Core services ──────────────────────────────────────────────────
    memory = Memory(db_path="memory/xclaw.db", context_path="memory/context.md")
    llm    = LLMRouter()

    # ── Tool Registry ──────────────────────────────────────────────────
    tools = ToolRegistry()
    register_all_tools(tools, memory=memory)

    # ── AgentLoop ──────────────────────────────────────────────────────
    agent_loop = AgentLoop(llm=llm, tools=tools, memory=memory)

    # ── Commander ──────────────────────────────────────────────────────
    commander = Commander(llm=llm, agent_loop=agent_loop, memory=memory)

    # ── Gateway ────────────────────────────────────────────────────────
    gateway = Gateway(handler=commander.handle)

    return gateway, memory, llm, tools


def main() -> None:
    _load_env()
    _setup_logging()
    log = logging.getLogger(__name__)

    parser = argparse.ArgumentParser(description="XClaw v1.0 — Data & Execution Layer")
    parser.add_argument("--interface", choices=["cli", "telegram", "web", "all"], default="web")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=int(os.getenv("XCLAW_PORT", "8502")))
    args = parser.parse_args()

    gateway, memory, llm, tools = _build_xclaw()

    providers = llm.available_providers()
    log.info("XClaw v1.0 starting — interface: %s", args.interface)
    log.info("LLM providers available: %s", providers or ["NONE — set API keys in .env"])
    log.info("Tools registered: %s", tools.tool_names())

    if not providers:
        print("\n" + "=" * 60)
        print("  [!] No LLM providers configured!")
        print("  Edit .env and set at least one of:")
        print("    GROQ_API_KEY, GEMINI_API_KEY, OPENAI_API_KEY")
        print("  Or install Ollama for local inference.")
        print("=" * 60 + "\n")

    # ── CLI ────────────────────────────────────────────────────────────
    if args.interface == "cli":
        async def _run_cli():
            from XClaw.interface.cli import XClawCLI
            cli = XClawCLI(gateway, memory)
            await cli.run()
        asyncio.run(_run_cli())

    # ── Telegram ───────────────────────────────────────────────────────
    elif args.interface == "telegram":
        async def _run_telegram():
            from XClaw.interface.telegram_iface import run_telegram
            await run_telegram(gateway)
        asyncio.run(_run_telegram())

    # ── Web / All ──────────────────────────────────────────────────────
    elif args.interface in ("web", "all"):
        try:
            import uvicorn
        except ImportError:
            print("uvicorn not installed. Run: pip install uvicorn")
            sys.exit(1)

        from XClaw.interface.web_app import create_xclaw_app
        app = create_xclaw_app(gateway, memory, llm, tools)

        async def _startup():
            if args.interface == "all":
                tg_token = os.getenv("TELEGRAM_BOT_TOKEN")
                if tg_token:
                    try:
                        from XClaw.interface.telegram_iface import run_telegram_async
                        asyncio.create_task(run_telegram_async(gateway))
                        log.info("Telegram bot started alongside web")
                    except Exception as exc:
                        log.warning("Telegram failed: %s", exc)

        print(f"\n  [XClaw v1.0] Dashboard: http://{args.host}:{args.port}")
        print(f"  [Tools] {len(tools.tool_names())} registered")
        print(f"  [LLM]   {providers or ['configure .env']}")
        print()

        uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
