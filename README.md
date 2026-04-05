# 🦀 XClaw x DClaw — Superpowered Multi-Agent Swarm Framework

> A proliferating swarm network of AI agents for deep data research, analysis, and execution.
> Built on Kali Linux, IoT devices, and smart LLM routing across Groq / Gemini / OpenAI / Ollama.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     XClaw x DClaw Framework                     │
├──────────────────────────┬──────────────────────────────────────┤
│   DClaw (Port 8501)      │   XClaw (Port 8502)                  │
│   Master Orchestrator    │   Data / Infra / Execution Layer     │
│   Dr.DJ — Web-First      │   NEXUS-01 — Terminal-First          │
│                          │                                      │
│  ┌─────────────────┐     │  ┌──────────────────────────────┐   │
│  │ Web Dashboard   │────▶│  │ CLI (Rich TUI)               │   │
│  │ Kanban Board    │     │  │ Web Dashboard (FastAPI)      │   │
│  │ Activity Feed   │     │  │ Telegram Bot                 │   │
│  │ Approval Queue  │     │  │ IoT Bridge (MQTT/SSH)        │   │
│  │ Terminal Panel  │     │  │ Kali Linux Bridge (Docker)   │   │
│  └─────────────────┘     │  └──────────────────────────────┘   │
│                          │                                      │
│  ┌─────────────────┐     │  ┌──────────────────────────────┐   │
│  │ Manager Agent   │────▶│  │ Crawler Swarm (CrewAI)       │   │
│  │ Orchestrator    │     │  │ Execution Agents             │   │
│  └─────────────────┘     │  │ Tool Registry (7+ tools)     │   │
│                          │  │ AgentLoop (ReAct)            │   │
│                          │  │ LLM Router (5 providers)     │   │
│                          │  │ Memory (SQLite)              │   │
│                          │  └──────────────────────────────┘   │
└──────────────────────────┴──────────────────────────────────────┘
         │                              │
         ▼                              ▼
    Redis Queue                  Kali Docker + IoT
```

---

## Quick Start

### Prerequisites
- Python 3.11+
- Docker Desktop (for Kali + Redis)
- At least one API key: Groq (free), Gemini, OpenAI, or Ollama (local)

### 1. Setup
```bash
# Clone / navigate to project
cd "d:/XClaw x DClaw"

# Copy env and fill in API keys
cp .env.example .env
# Edit .env — set GROQ_API_KEY (free at console.groq.com)

# Install dependencies
pip install -r requirements.txt

# Install as package (fixes all imports)
pip install -e .
```

### 2. Start Infrastructure
```bash
# Start Redis + Kali
docker-compose up -d redis kali
```

### 3. Launch XClaw (Terminal 1)
```bash
# Web interface (default)
python -m XClaw.main

# CLI / Terminal-first
python -m XClaw.main --interface cli

# Telegram bot
python -m XClaw.main --interface telegram

# All interfaces simultaneously
python -m XClaw.main --interface all
```

### 4. Launch DClaw (Terminal 2)
```bash
python -m DClaw.main
```

### 5. Access Dashboards
| Dashboard | URL | Manager |
|-----------|-----|---------|
| XClaw (Terminal+Web) | http://localhost:8502 | NEXUS-01 |
| DClaw (Web-First) | http://localhost:8501 | Dr.DJ |

---

## LLM Routing

XClaw uses a smart 3-tier routing system with automatic fallback:

| Tier | Providers | Use Case |
|------|-----------|----------|
| Cheap | Groq Fast, Gemini Flash | Simple queries, fast responses |
| Standard | Groq Standard, Gemini Pro, OpenAI Mini | Research, analysis |
| Premium | OpenAI Full, DO GenAI | Complex reasoning, strategy |
| Local | Ollama | Offline / private |

Set keys in `.env` — unused providers are automatically skipped.

---

## XClaw Interfaces

| Interface | Command | Focus |
|-----------|---------|-------|
| CLI (TUI) | `--interface cli` | Terminal-first, Rich UI |
| Web | `--interface web` | FastAPI + custom HTML |
| Telegram | `--interface telegram` | Remote mobile access |
| All | `--interface all` | Web + Telegram simultaneously |

### CLI Commands
```
/help          — show commands
/tools         — list registered tools
/history       — recent executions
/tasks         — session tasks
/status        — LLM provider status
/kali <tool>   — run Kali tool directly
/pi <cmd>      — SSH Raspberry Pi
/quit          — exit
```

---

## DClaw Dashboard Features

- **🎯 Orchestrate** — Enter business goals, delegate to XClaw swarm
- **📋 Kanban** — Visual task board (Backlog → In Progress → Delegated → Done)
- **💻 Terminal** — Direct command access with `/help`, `/status`, `/tasks`
- **⚠️ Approvals** — Human-in-loop queue for sensitive operations

---

## Built-in Tools (XClaw)

| Tool | Description |
|------|-------------|
| `web_search` | DuckDuckGo search |
| `web_crawl` | Fetch + parse any URL |
| `kali_tool` | Execute Kali Linux tools via Docker |
| `iot_send` | MQTT message to Pi/ESP32 |
| `pi_ssh` | SSH command on Raspberry Pi |
| `research_summary` | Deep web research + summarization |
| `memory_recall` | Recall from persistent memory |

---

## Docker (Full Stack)
```bash
# Start everything
docker-compose up -d

# With monitoring (Prometheus + Grafana)
docker-compose --profile monitoring up -d

# Logs
docker-compose logs -f xclaw
docker-compose logs -f dclaw
```

---

## Project Structure
```
XClaw x DClaw/
├── XClaw/                    # Data/Infra Layer (NEXUS-01)
│   ├── brain/
│   │   ├── llm_router.py    # Smart LLM routing (5 providers, 3 tiers)
│   │   └── config.yaml      # Provider configuration
│   ├── core/
│   │   ├── gateway.py       # Channel normalizer (CLI/Web/Telegram/IoT/DClaw)
│   │   ├── agent_loop.py    # ReAct loop (parallel tools, context compression)
│   │   ├── commander.py     # Request router + human-in-loop
│   │   ├── memory.py        # SQLite persistence
│   │   └── tool_registry.py # Tool registration + parallel execution
│   ├── agents/
│   │   ├── tools.py         # Built-in tools (search, crawl, kali, iot, pi)
│   │   ├── crawler_swarm.py # CrewAI crawler swarm
│   │   └── execution_agents.py
│   ├── interface/
│   │   ├── cli.py           # Rich TUI terminal
│   │   ├── web_app.py       # FastAPI web dashboard
│   │   └── telegram_iface.py # Telegram bot
│   ├── infra/
│   │   └── kali_bridge.py   # Docker Kali tool execution
│   └── main.py              # Entry point
├── DClaw/                    # Master Orchestrator (Dr.DJ)
│   ├── agents/
│   │   └── manager_agent.py # Delegation manager
│   ├── interface/
│   │   ├── web_app.py       # FastAPI backend
│   │   └── dclaw_dashboard.html  # Visual SPA dashboard
│   └── main.py              # Entry point
├── shared/
│   ├── comms.py             # Inter-Claw Redis communication
│   └── utils.py             # Logging, config helpers
├── config/
│   ├── xclaw_config.yaml
│   └── dclaw_config.yaml
├── memory/                   # Auto-created: SQLite DB + logs
├── .env.example             # Environment template
├── docker-compose.yml       # Full stack
├── Dockerfile.xclaw
├── Dockerfile.dclaw
├── requirements.txt
└── setup.py
```

---

## Feasibility & Production Notes

- **Scalable**: Docker Swarm / Kubernetes ready (Helm charts next)
- **Secure**: Kali tools isolated in Docker, human-in-loop for sensitive ops
- **Resilient**: LLM circuit breaker, automatic provider fallback
- **Extensible**: Add tools via `register_all_tools()`, add channels via `Channel` enum
- **Persistent**: SQLite memory (upgrade to Postgres via SQLAlchemy)

**Status**: v1.0 — Core framework complete. Ready for immediate use and expansion.
