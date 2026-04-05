"""
XClaw CLI Interface — Terminal-first, Rich TUI.

Usage:
    python -m XClaw.main --interface cli

Commands:
    /quit /exit /q   — exit
    /history         — show recent executions
    /tasks           — list tasks for this session
    /tools           — list registered tools
    /status          — show LLM provider status
    /kali <cmd>      — run Kali tool directly
    /pi <cmd>        — SSH command on Pi
    /help            — show help
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from typing import TYPE_CHECKING

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt
from rich.markdown import Markdown
from rich.live import Live
from rich.spinner import Spinner
from rich.text import Text

if TYPE_CHECKING:
    from XClaw.core.gateway import Gateway
    from XClaw.core.memory import Memory

logger = logging.getLogger(__name__)
console = Console()

_BANNER = """
╔══════════════════════════════════════════════════════════╗
║   ██╗  ██╗ ██████╗██╗      █████╗ ██╗    ██╗           ║
║   ╚██╗██╔╝██╔════╝██║     ██╔══██╗██║    ██║           ║
║    ╚███╔╝ ██║     ██║     ███████║██║ █╗ ██║           ║
║    ██╔██╗ ██║     ██║     ██╔══██║██║███╗██║           ║
║   ██╔╝ ██╗╚██████╗███████╗██║  ██║╚███╔███╔╝           ║
║   ╚═╝  ╚═╝ ╚═════╝╚══════╝╚═╝  ╚═╝ ╚══╝╚══╝            ║
║                                                          ║
║   Terminal-First | Kali | IoT | Swarm | NEXUS-01        ║
╚══════════════════════════════════════════════════════════╝
"""

_HELP = """
## XClaw CLI Commands

| Command | Description |
|---------|-------------|
| `/quit` `/exit` `/q` | Exit XClaw |
| `/history` | Show recent executions |
| `/tasks` | List tasks for this session |
| `/tools` | List all registered tools |
| `/status` | Show LLM provider status |
| `/kali <tool> [args]` | Run Kali Linux tool directly |
| `/pi <command>` | SSH command on Raspberry Pi |
| `/help` | Show this help |

Anything else is sent to XClaw as a research/execution request.
"""


class XClawCLI:
    def __init__(self, gateway: "Gateway", memory: "Memory") -> None:
        self._gateway    = gateway
        self._memory     = memory
        self._session_id = f"cli-{uuid.uuid4().hex[:8]}"

    async def run(self) -> None:
        console.print(Panel(_BANNER, style="bold cyan", border_style="cyan"))
        console.print(f"[dim]Session: {self._session_id}[/dim]\n")
        console.print("[yellow]Type your request or /help for commands[/yellow]\n")

        while True:
            try:
                text = Prompt.ask("[bold cyan]XClaw ›[/bold cyan]").strip()
            except (EOFError, KeyboardInterrupt):
                console.print("\n[cyan]Goodbye. XClaw out.[/cyan]")
                break

            if not text:
                continue

            if text.lower() in {"/quit", "/exit", "/q"}:
                console.print("[cyan]Goodbye. XClaw out.[/cyan]")
                break

            if text == "/help":
                console.print(Markdown(_HELP))
                continue

            if text == "/tools":
                await self._show_tools()
                continue

            if text == "/history":
                await self._show_history()
                continue

            if text == "/tasks":
                await self._show_tasks()
                continue

            if text == "/status":
                await self._show_status()
                continue

            if text.startswith("/kali "):
                cmd = text[6:].strip()
                await self._run_kali(cmd)
                continue

            if text.startswith("/pi "):
                cmd = text[4:].strip()
                await self._run_pi(cmd)
                continue

            # Regular request → Gateway
            await self._handle_request(text)

    async def _handle_request(self, text: str) -> None:
        from XClaw.core.gateway import Channel
        with console.status("[bold cyan]XClaw thinking...[/bold cyan]", spinner="dots"):
            try:
                response = await self._gateway.handle(text, Channel.CLI, self._session_id)
                console.print(Panel(
                    Markdown(response.text),
                    title="[bold cyan]XClaw[/bold cyan]",
                    border_style="cyan",
                ))
                if response.requires_approval:
                    console.print("[bold red]⚠ Requires human approval via admin dashboard[/bold red]")
            except Exception as exc:
                console.print(f"[red]Error: {exc}[/red]")

    async def _show_tools(self) -> None:
        table = Table(title="Registered XClaw Tools", border_style="cyan")
        table.add_column("Tool", style="cyan")
        table.add_column("Description", style="white")
        # Tools listed from gateway's commander's agent_loop's tools
        tools_list = [
            ("web_search",       "Search the web using DuckDuckGo"),
            ("web_crawl",        "Fetch and extract text from a URL"),
            ("kali_tool",        "Execute Kali Linux tool in Docker"),
            ("iot_send",         "Send MQTT message to IoT device"),
            ("pi_ssh",           "SSH command on Raspberry Pi"),
            ("research_summary", "Search and summarize research"),
            ("memory_recall",    "Recall context from XClaw memory"),
        ]
        for name, desc in tools_list:
            table.add_row(name, desc)
        console.print(table)

    async def _show_history(self) -> None:
        execs = self._memory.get_executions(self._session_id, limit=5)
        if not execs:
            console.print("[dim]No history yet.[/dim]")
            return
        table = Table(title="Recent Executions", border_style="cyan")
        table.add_column("Time", style="dim")
        table.add_column("Summary", style="white")
        for e in execs:
            table.add_row(e["executed_at"][:19], e["summary"])
        console.print(table)

    async def _show_tasks(self) -> None:
        tasks = self._memory.get_tasks(self._session_id)
        if not tasks:
            console.print("[dim]No tasks yet.[/dim]")
            return
        table = Table(title="Tasks", border_style="cyan")
        table.add_column("ID", style="dim")
        table.add_column("Title", style="white")
        table.add_column("Status", style="cyan")
        table.add_column("Priority", style="yellow")
        for t in tasks:
            table.add_row(t["id"], t["title"], t["status"], t["priority"])
        console.print(table)

    async def _show_status(self) -> None:
        console.print(Panel(
            "[cyan]LLM Router Status[/cyan]\n"
            "Set API keys in .env to activate providers:\n"
            "  GROQ_API_KEY, GEMINI_API_KEY, OPENAI_API_KEY\n"
            "  DO_API_KEY, OLLAMA_HOST (local)\n\n"
            "Tiers: cheap → standard → premium (auto-escalation)",
            title="[bold]XClaw Brain Status[/bold]",
            border_style="cyan",
        ))

    async def _run_kali(self, cmd: str) -> None:
        from XClaw.agents.tools import kali_tool
        parts = cmd.split(maxsplit=1)
        tool  = parts[0]
        args  = parts[1] if len(parts) > 1 else ""
        with console.status(f"[cyan]Running Kali: {tool}...[/cyan]"):
            result = await kali_tool(tool, args)
        console.print(Panel(result, title=f"[cyan]Kali: {tool}[/cyan]", border_style="red"))

    async def _run_pi(self, cmd: str) -> None:
        from XClaw.agents.tools import pi_ssh
        with console.status(f"[cyan]SSH Pi: {cmd}...[/cyan]"):
            result = await pi_ssh(cmd)
        console.print(Panel(result, title="[cyan]Pi SSH[/cyan]", border_style="green"))
