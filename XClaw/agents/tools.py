"""
XClaw Built-in Tools — registered into ToolRegistry for the AgentLoop.

Includes:
  - web_search: DuckDuckGo search
  - web_crawl: Fetch and parse a URL
  - kali_tool: Execute a Kali Linux tool via Docker
  - iot_send: Send MQTT message to Pi/ESP32
  - pi_ssh: SSH command on Raspberry Pi
  - memory_recall: Recall from XClaw memory
  - research_summary: Summarize research findings
"""

from __future__ import annotations

import asyncio
import logging
import subprocess
from typing import TYPE_CHECKING

import httpx
from bs4 import BeautifulSoup

if TYPE_CHECKING:
    from XClaw.core.tool_registry import ToolRegistry
    from XClaw.core.memory import Memory

logger = logging.getLogger(__name__)


async def web_search(query: str) -> str:
    """Search the web using DuckDuckGo and return top results."""
    try:
        url = f"https://html.duckduckgo.com/html/?q={query.replace(' ', '+')}"
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(resp.text, "html.parser")
        results = []
        for r in soup.select(".result__body")[:5]:
            title = r.select_one(".result__title")
            snippet = r.select_one(".result__snippet")
            if title and snippet:
                results.append(f"• {title.get_text(strip=True)}\n  {snippet.get_text(strip=True)}")
        return "\n\n".join(results) if results else f"No results found for: {query}"
    except Exception as exc:
        return f"Search error: {exc}"


async def web_crawl(url: str) -> str:
    """Fetch and extract text content from a URL."""
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = soup.get_text(separator="\n", strip=True)
        lines = [l for l in text.splitlines() if len(l.strip()) > 20]
        return "\n".join(lines[:100])
    except Exception as exc:
        return f"Crawl error for {url}: {exc}"


async def kali_tool(tool: str, args: str = "") -> str:
    """Execute a Kali Linux tool inside the xclaw_kali Docker container."""
    try:
        cmd = ["docker", "exec", "xclaw_kali", "/bin/bash", "-c", f"{tool} {args}"]
        result = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        )
        output = result.stdout or result.stderr
        return output[:3000] if output else f"No output from {tool}"
    except Exception as exc:
        return f"Kali tool error ({tool}): {exc}"


async def iot_send(topic: str, message: str) -> str:
    """Send an MQTT message to an IoT device (Pi/ESP32)."""
    try:
        import paho.mqtt.publish as publish
        import os
        broker = os.getenv("MQTT_BROKER", "localhost")
        publish.single(topic, message, hostname=broker)
        return f"Sent to {topic}: {message}"
    except Exception as exc:
        return f"IoT send error: {exc}"


async def pi_ssh(command: str) -> str:
    """Execute a command on Raspberry Pi via SSH."""
    try:
        import paramiko
        import os
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(
            os.getenv("PI_SSH_HOST", "raspberrypi.local"),
            username=os.getenv("PI_SSH_USER", "pi"),
            password=os.getenv("PI_SSH_PASS", ""),
        )
        _, stdout, stderr = ssh.exec_command(command)
        result = stdout.read().decode() or stderr.read().decode()
        ssh.close()
        return result[:2000]
    except Exception as exc:
        return f"Pi SSH error: {exc}"


async def research_summary(topic: str) -> str:
    """Search and summarize research on a topic using web search."""
    search_result = await web_search(topic)
    return f"Research on '{topic}':\n\n{search_result}"


def register_all_tools(registry: "ToolRegistry", memory: "Memory | None" = None) -> None:
    """Register all built-in XClaw tools into the registry."""
    registry.register(web_search,       description="Search the web using DuckDuckGo")
    registry.register(web_crawl,        description="Fetch and extract text content from a URL")
    registry.register(kali_tool,        description="Execute a Kali Linux tool in Docker container")
    registry.register(iot_send,         description="Send MQTT message to IoT device (Pi/ESP32)")
    registry.register(pi_ssh,           description="Execute SSH command on Raspberry Pi")
    registry.register(research_summary, description="Search and summarize research on a topic")

    if memory:
        async def memory_recall(query: str) -> str:
            """Recall recent context and executions from XClaw memory."""
            context = memory.get_context()
            return f"Context:\n{context[:1000]}"
        registry.register(memory_recall, description="Recall context from XClaw memory")

    logger.info("[tools] registered %d built-in tools", len(registry.tool_names()))
