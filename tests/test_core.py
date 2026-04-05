"""
XClaw x DClaw — Core Unit Tests
Run: python tests/test_core.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PASS = 0
FAIL = 0

def check(name, condition, detail=""):
    global PASS, FAIL
    if condition:
        print(f"  [OK] {name}")
        PASS += 1
    else:
        print(f"  [FAIL] {name}" + (f": {detail}" if detail else ""))
        FAIL += 1

def section(title):
    print(f"\n{'='*50}")
    print(f"  {title}")
    print('='*50)

# ── Test 1: Memory ────────────────────────────────────────────
section("Test 1: Memory (SQLite)")
try:
    from XClaw.core.memory import Memory
    m = Memory(db_path="memory/test.db", context_path="memory/test_context.md")
    sid = "test-session-001"

    m.add_message(sid, "user", "Hello XClaw")
    m.add_message(sid, "xclaw", "Hello! Ready to execute.")
    msgs = m.get_recent_messages(sid)
    check("Messages stored/retrieved", len(msgs) == 2, f"got {len(msgs)}")

    task_id = m.add_task(sid, "Test market research", "high")
    check("Task created", bool(task_id), task_id)

    m.update_task_status(task_id, "in_progress")
    tasks = m.get_tasks(sid)
    check("Task status updated", tasks[0]["status"] == "in_progress", tasks[0]["status"])
    check("Task title correct", tasks[0]["title"] == "Test market research")

    m.save_execution(sid, "Test execution", ["result1", "result2"])
    execs = m.get_executions(sid)
    check("Execution saved", len(execs) == 1)

    ctx = m.get_context()
    check("Context file readable", isinstance(ctx, str))

    all_tasks = m.get_all_tasks()
    check("get_all_tasks works", len(all_tasks) >= 1)

except Exception as e:
    print(f"  [FAIL] Memory exception: {e}")
    FAIL += 1

# ── Test 2: Tool Registry ─────────────────────────────────────
section("Test 2: Tool Registry")
try:
    from XClaw.core.tool_registry import ToolRegistry
    from XClaw.agents.tools import register_all_tools

    reg = ToolRegistry()
    register_all_tools(reg, memory=m)

    tools = reg.tool_names()
    check("Tools registered (>=6)", len(tools) >= 6, f"got {len(tools)}: {tools}")
    check("web_search registered", "web_search" in tools)
    check("web_crawl registered", "web_crawl" in tools)
    check("kali_tool registered", "kali_tool" in tools)
    check("iot_send registered", "iot_send" in tools)
    check("pi_ssh registered", "pi_ssh" in tools)
    check("research_summary registered", "research_summary" in tools)
    check("memory_recall registered", "memory_recall" in tools)

    schema = reg.as_openai_tools()
    check("OpenAI schema generated", len(schema) == len(tools))
    check("Schema has type=function", all(s["type"] == "function" for s in schema))

except Exception as e:
    print(f"  [FAIL] Tool Registry exception: {e}")
    FAIL += 1

# ── Test 3: Gateway ───────────────────────────────────────────
section("Test 3: Gateway + Channel")
try:
    import asyncio
    from XClaw.core.gateway import Gateway, Channel, Request, Response

    async def mock_handler(req: Request) -> Response:
        return Response(text=f"Echo: {req.text}", requires_approval=False)

    gw = Gateway(handler=mock_handler)
    check("Gateway created", gw is not None)

    result = asyncio.run(gw.handle("test query", Channel.CLI, "test-session"))
    check("Gateway.handle returns Response", isinstance(result, Response))
    check("Response text correct", result.text == "Echo: test query", result.text)
    check("Channel.CLI exists", Channel.CLI is not None)
    check("Channel.WEB exists", Channel.WEB is not None)
    check("Channel.TELEGRAM exists", Channel.TELEGRAM is not None)
    check("Channel.DCLAW exists", Channel.DCLAW is not None)

except Exception as e:
    print(f"  [FAIL] Gateway exception: {e}")
    FAIL += 1

# ── Test 4: Commander ─────────────────────────────────────────
section("Test 4: Commander (sensitive detection)")
try:
    import asyncio
    from XClaw.core.commander import Commander
    from XClaw.core.tool_registry import ToolRegistry
    from XClaw.core.agent_loop import AgentLoop
    from XClaw.brain.llm_router import LLMRouter

    # Mock LLM router (no API keys needed)
    class MockLLM:
        _system_prompt = "You are XClaw. Date: {date}"
        def available_providers(self): return []
        def routing_summary(self): return {}
        async def complete(self, text, session_id=""): return f"Mock response to: {text}"

    mock_llm = MockLLM()
    reg2 = ToolRegistry()
    loop = AgentLoop(llm=mock_llm, tools=reg2, memory=m)
    cmd = Commander(llm=mock_llm, agent_loop=loop, memory=m)
    check("Commander created", cmd is not None)

    # Test sensitive detection
    from XClaw.core.gateway import Request, Channel
    sensitive_req = Request(text="rm -rf /important", channel=Channel.CLI, session_id="test")
    resp = asyncio.run(cmd.handle(sensitive_req))
    check("Sensitive op detected", resp.requires_approval is True, resp.text[:60])

except Exception as e:
    print(f"  [FAIL] Commander exception: {e}")
    FAIL += 1

# ── Test 5: DClaw FastAPI app ─────────────────────────────────
section("Test 5: DClaw FastAPI App")
try:
    from DClaw.interface.web_app import create_dclaw_app
    app = create_dclaw_app(xclaw_gateway=None, memory=m)
    check("DClaw app created", app is not None)
    check("DClaw app title", app.title == "DClaw")

    # Check routes exist
    routes = [r.path for r in app.routes]
    check("/ route exists", "/" in routes)
    check("/delegate route exists", "/delegate" in routes)
    check("/api/status route exists", "/api/status" in routes)
    check("/api/tasks route exists", "/api/tasks" in routes)

except Exception as e:
    print(f"  [FAIL] DClaw app exception: {e}")
    FAIL += 1

# ── Test 6: XClaw FastAPI app ─────────────────────────────────
section("Test 6: XClaw FastAPI App")
try:
    from XClaw.interface.web_app import create_xclaw_app
    from XClaw.core.tool_registry import ToolRegistry

    class MockLLM2:
        def available_providers(self): return ["mock"]
        def routing_summary(self): return {"tier": "standard"}

    mock_llm2 = MockLLM2()
    reg3 = ToolRegistry()

    async def mock_gw_handler(req):
        from XClaw.core.gateway import Response
        return Response(text="XClaw mock response")

    from XClaw.core.gateway import Gateway
    gw2 = Gateway(handler=mock_gw_handler)

    app2 = create_xclaw_app(gateway=gw2, memory=m, llm=mock_llm2, tools=reg3)
    check("XClaw app created", app2 is not None)
    check("XClaw app title", app2.title == "XClaw")

    routes2 = [r.path for r in app2.routes]
    check("/ route exists", "/" in routes2)
    check("/chat route exists", "/chat" in routes2)
    check("/api/status route exists", "/api/status" in routes2)

except Exception as e:
    print(f"  [FAIL] XClaw app exception: {e}")
    FAIL += 1

# ── Cleanup ───────────────────────────────────────────────────
try:
    os.remove("memory/test.db")
    os.remove("memory/test_context.md")
except Exception:
    pass

# ── Summary ───────────────────────────────────────────────────
print(f"\n{'='*50}")
print(f"  RESULTS: {PASS} passed / {FAIL} failed")
print('='*50)
if FAIL == 0:
    print("  ✅ ALL TESTS PASSED")
else:
    print(f"  ❌ {FAIL} TEST(S) FAILED")
    sys.exit(1)
