"""
XClaw Web Dashboard — Terminal-first + Web access.
FastAPI backend + Streamlit-style frontend via FastAPI HTML.
Focused on: Kali tools, IoT devices, swarm agents, real-time output.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

if TYPE_CHECKING:
    from XClaw.brain.llm_router import LLMRouter
    from XClaw.core.gateway import Gateway
    from XClaw.core.memory import Memory
    from XClaw.core.tool_registry import ToolRegistry

logger = logging.getLogger(__name__)

_XCLAW_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>XClaw — NEXUS-01</title>
<style>
  :root {
    --bg: #0a0e1a; --bg2: #0f1629; --bg3: #1a2035;
    --cyan: #00d4ff; --green: #00ff88; --red: #ff4444;
    --yellow: #ffcc00; --text: #e0e8ff; --dim: #6b7db3;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: var(--bg); color: var(--text); font-family: 'Courier New', monospace; height: 100vh; display: flex; flex-direction: column; }
  header { background: var(--bg2); border-bottom: 1px solid var(--cyan); padding: 12px 20px; display: flex; align-items: center; gap: 16px; }
  header h1 { color: var(--cyan); font-size: 1.4rem; letter-spacing: 2px; }
  header .badge { background: var(--bg3); border: 1px solid var(--cyan); color: var(--cyan); padding: 2px 10px; border-radius: 12px; font-size: 0.75rem; }
  .status-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--green); animation: pulse 2s infinite; }
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.4} }
  .main { display: flex; flex: 1; overflow: hidden; }
  .sidebar { width: 220px; background: var(--bg2); border-right: 1px solid #1e2d4a; padding: 16px; display: flex; flex-direction: column; gap: 8px; overflow-y: auto; }
  .sidebar h3 { color: var(--dim); font-size: 0.7rem; letter-spacing: 2px; text-transform: uppercase; margin-bottom: 4px; }
  .sidebar-btn { background: var(--bg3); border: 1px solid #1e2d4a; color: var(--text); padding: 8px 12px; border-radius: 6px; cursor: pointer; font-family: monospace; font-size: 0.85rem; text-align: left; transition: all 0.2s; }
  .sidebar-btn:hover { border-color: var(--cyan); color: var(--cyan); }
  .sidebar-btn.active { border-color: var(--cyan); color: var(--cyan); background: #0d1f3a; }
  .content { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
  .terminal { flex: 1; overflow-y: auto; padding: 16px; background: var(--bg); font-size: 0.9rem; line-height: 1.6; }
  .terminal .line { margin-bottom: 4px; }
  .terminal .line.user { color: var(--cyan); }
  .terminal .line.xclaw { color: var(--green); }
  .terminal .line.tool { color: var(--yellow); }
  .terminal .line.error { color: var(--red); }
  .terminal .line.dim { color: var(--dim); }
  .input-bar { background: var(--bg2); border-top: 1px solid #1e2d4a; padding: 12px 16px; display: flex; gap: 10px; align-items: center; }
  .input-bar input { flex: 1; background: var(--bg3); border: 1px solid #1e2d4a; color: var(--text); padding: 10px 14px; border-radius: 6px; font-family: monospace; font-size: 0.9rem; outline: none; transition: border 0.2s; }
  .input-bar input:focus { border-color: var(--cyan); }
  .input-bar button { background: var(--cyan); color: var(--bg); border: none; padding: 10px 20px; border-radius: 6px; cursor: pointer; font-family: monospace; font-weight: bold; transition: opacity 0.2s; }
  .input-bar button:hover { opacity: 0.85; }
  .metrics { display: flex; gap: 8px; padding: 8px 16px; background: var(--bg2); border-bottom: 1px solid #1e2d4a; flex-wrap: wrap; }
  .metric { background: var(--bg3); border: 1px solid #1e2d4a; padding: 4px 12px; border-radius: 4px; font-size: 0.75rem; }
  .metric span { color: var(--cyan); }
  .tools-panel { display: none; padding: 16px; overflow-y: auto; }
  .tools-panel.active { display: block; }
  .tool-card { background: var(--bg3); border: 1px solid #1e2d4a; border-radius: 8px; padding: 12px; margin-bottom: 8px; cursor: pointer; transition: border 0.2s; }
  .tool-card:hover { border-color: var(--cyan); }
  .tool-card h4 { color: var(--cyan); font-size: 0.9rem; }
  .tool-card p { color: var(--dim); font-size: 0.8rem; margin-top: 4px; }
</style>
</head>
<body>
<header>
  <div class="status-dot"></div>
  <h1>🦀 XCLAW</h1>
  <span class="badge">NEXUS-01</span>
  <span class="badge">Terminal-First</span>
  <span class="badge" id="provider-badge">LLM: Loading...</span>
  <span class="badge" style="margin-left:auto; color: var(--dim);" id="session-badge">Session: --</span>
</header>
<div class="metrics">
  <div class="metric">Tools: <span id="tool-count">7</span></div>
  <div class="metric">Kali: <span id="kali-status">Docker</span></div>
  <div class="metric">IoT: <span id="iot-status">MQTT</span></div>
  <div class="metric">Swarm: <span id="swarm-status">Ready</span></div>
  <div class="metric">Tier: <span id="tier-status">auto</span></div>
</div>
<div class="main">
  <div class="sidebar">
    <h3>Interfaces</h3>
    <button class="sidebar-btn active" onclick="setView('terminal')">💻 Terminal</button>
    <button class="sidebar-btn" onclick="setView('tools')">🔧 Tools</button>
    <h3 style="margin-top:12px">Quick Actions</h3>
    <button class="sidebar-btn" onclick="quickCmd('web_search')">🌐 Web Search</button>
    <button class="sidebar-btn" onclick="quickCmd('kali_tool')">🔴 Kali Tool</button>
    <button class="sidebar-btn" onclick="quickCmd('iot_send')">📡 IoT Send</button>
    <button class="sidebar-btn" onclick="quickCmd('pi_ssh')">🍓 Pi SSH</button>
    <button class="sidebar-btn" onclick="quickCmd('research_summary')">📊 Research</button>
    <h3 style="margin-top:12px">Kali Tools</h3>
    <button class="sidebar-btn" onclick="sendKali('nmap')">nmap</button>
    <button class="sidebar-btn" onclick="sendKali('nikto')">nikto</button>
    <button class="sidebar-btn" onclick="sendKali('sqlmap')">sqlmap</button>
    <button class="sidebar-btn" onclick="sendKali('hydra')">hydra</button>
    <button class="sidebar-btn" onclick="sendKali('metasploit')">metasploit</button>
  </div>
  <div class="content">
    <div class="terminal" id="terminal">
      <div class="line dim">╔══════════════════════════════════════════╗</div>
      <div class="line dim">║  XClaw Terminal — Kali | IoT | Swarm     ║</div>
      <div class="line dim">╚══════════════════════════════════════════╝</div>
      <div class="line dim">Type your request below. Use sidebar for quick actions.</div>
      <div class="line dim">─────────────────────────────────────────────────────</div>
    </div>
    <div class="tools-panel" id="tools-panel">
      <h3 style="color:var(--cyan); margin-bottom:12px">Registered Tools</h3>
      <div class="tool-card" onclick="fillInput('Search the web for: ')"><h4>🌐 web_search</h4><p>DuckDuckGo search with result extraction</p></div>
      <div class="tool-card" onclick="fillInput('Crawl this URL: ')"><h4>🕷️ web_crawl</h4><p>Fetch and parse text from any URL</p></div>
      <div class="tool-card" onclick="fillInput('Run Kali tool: nmap -sV ')"><h4>🔴 kali_tool</h4><p>Execute Kali Linux tools via Docker</p></div>
      <div class="tool-card" onclick="fillInput('Send IoT message to topic: ')"><h4>📡 iot_send</h4><p>MQTT message to Pi/ESP32 devices</p></div>
      <div class="tool-card" onclick="fillInput('SSH Pi command: ')"><h4>🍓 pi_ssh</h4><p>SSH command execution on Raspberry Pi</p></div>
      <div class="tool-card" onclick="fillInput('Research and summarize: ')"><h4>📊 research_summary</h4><p>Deep web research and summarization</p></div>
      <div class="tool-card" onclick="fillInput('Recall context about: ')"><h4>🧠 memory_recall</h4><p>Recall from XClaw persistent memory</p></div>
    </div>
    <div class="input-bar">
      <input type="text" id="input" placeholder="Enter request, /kali nmap, /pi uname -a, or any query..." onkeydown="if(event.key==='Enter')send()">
      <button onclick="send()">EXECUTE ▶</button>
    </div>
  </div>
</div>
<script>
  const sessionId = 'web-' + Math.random().toString(36).substr(2,8);
  document.getElementById('session-badge').textContent = 'Session: ' + sessionId;
  let ws;

  function connectWS() {
    ws = new WebSocket(`ws://${location.host}/ws/${sessionId}`);
    ws.onmessage = (e) => {
      const data = JSON.parse(e.data);
      if (data.type === 'response') appendLine(data.text, 'xclaw');
      else if (data.type === 'tool') appendLine('⚙ Tool: ' + data.name, 'tool');
      else if (data.type === 'error') appendLine('✗ ' + data.text, 'error');
      else if (data.type === 'status') {
        document.getElementById('provider-badge').textContent = 'LLM: ' + data.provider;
        document.getElementById('tier-status').textContent = data.tier || 'auto';
      }
    };
    ws.onclose = () => setTimeout(connectWS, 2000);
  }
  connectWS();

  function appendLine(text, cls='') {
    const t = document.getElementById('terminal');
    const d = document.createElement('div');
    d.className = 'line ' + cls;
    if (cls === 'xclaw') d.innerHTML = '<span style="color:var(--dim)">XClaw › </span>' + escHtml(text);
    else if (cls === 'user') d.innerHTML = '<span style="color:var(--cyan)">You › </span>' + escHtml(text);
    else d.textContent = text;
    t.appendChild(d);
    t.scrollTop = t.scrollHeight;
  }

  function escHtml(s) { return s.replace(/&/g,'&amp;').replace(/</g,'<').replace(/>/g,'>'); }

  async function send() {
    const inp = document.getElementById('input');
    const text = inp.value.trim();
    if (!text) return;
    inp.value = '';
    appendLine(text, 'user');
    appendLine('Processing...', 'dim');
    try {
      const r = await fetch('/chat', {
        method: 'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({text, session_id: sessionId})
      });
      const data = await r.json();
      // Remove "Processing..." line
      const t = document.getElementById('terminal');
      t.removeChild(t.lastChild);
      appendLine(data.response, 'xclaw');
    } catch(e) { appendLine('Error: ' + e, 'error'); }
  }

  function setView(view) {
    document.querySelectorAll('.sidebar-btn').forEach(b => b.classList.remove('active'));
    event.target.classList.add('active');
    document.getElementById('terminal').style.display = view === 'terminal' ? 'block' : 'none';
    document.getElementById('tools-panel').classList.toggle('active', view === 'tools');
  }

  function quickCmd(tool) {
    const prompts = {
      web_search: 'Search the web for: ',
      kali_tool: 'Run Kali tool nmap with args: -sV localhost',
      iot_send: 'Send IoT message to topic xclaw/cmd: hello',
      pi_ssh: 'SSH Pi command: uname -a',
      research_summary: 'Research and summarize: '
    };
    document.getElementById('input').value = prompts[tool] || tool + ': ';
    document.getElementById('input').focus();
  }

  function sendKali(tool) {
    document.getElementById('input').value = `Run Kali tool ${tool} with args: --help`;
    document.getElementById('input').focus();
  }

  function fillInput(text) {
    document.getElementById('input').value = text;
    document.getElementById('input').focus();
    setView('terminal');
  }
</script>
</body>
</html>
"""


def create_xclaw_app(
    gateway: "Gateway",
    memory: "Memory",
    llm: "LLMRouter",
    tools: "ToolRegistry",
) -> FastAPI:
    app = FastAPI(title="XClaw", version="1.0.0")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

    @app.get("/", response_class=HTMLResponse)
    async def dashboard():
        return _XCLAW_HTML

    @app.post("/chat")
    async def chat(request: Request):
        from XClaw.core.gateway import Channel
        body       = await request.json()
        text       = body.get("text", "")
        session_id = body.get("session_id", f"web-{uuid.uuid4().hex[:8]}")
        try:
            response = await gateway.handle(text, Channel.WEB, session_id)
            return {"response": response.text, "requires_approval": response.requires_approval}
        except Exception as exc:
            return {"response": f"Error: {exc}", "requires_approval": False}

    @app.get("/api/status")
    async def status():
        providers = llm.available_providers()
        return {
            "providers":  providers,
            "tools":      tools.tool_names(),
            "routing":    llm.routing_summary(),
            "status":     "online",
        }

    @app.get("/api/tasks")
    async def get_tasks():
        return {"tasks": memory.get_all_tasks()}

    @app.websocket("/ws/{session_id}")
    async def websocket_endpoint(websocket: WebSocket, session_id: str):
        await websocket.accept()
        providers = llm.available_providers()
        await websocket.send_json({
            "type":     "status",
            "provider": providers[0] if providers else "none",
            "tier":     "auto",
        })
        try:
            while True:
                data = await websocket.receive_text()
                msg  = json.loads(data)
                await websocket.send_json({"type": "tool", "name": "processing"})
        except WebSocketDisconnect:
            pass

    return app
