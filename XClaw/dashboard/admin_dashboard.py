import streamlit as st
import yaml
import subprocess
from XClaw.data_layer import DataLayer
from XClaw.agents.crawler_swarm import CrawlerSwarm
from XClaw.cli import main as cli_main  # Not direct, but link
from XClaw.telegram_bot import main as tg_main
from XClaw.iot_bridge import bridge
from shared.utils import load_config

st.set_page_config(page_title="XClaw Multi-Modal Dashboard", layout="wide")

config = load_config('../../config/xclaw_config.yaml')

# Sidebar Auth
with st.sidebar:
    st.title("🔐 Auth")
    key = st.text_input("Key", type="password")
    if st.button("Login") and key == config['dashboard']['auth_key']:
        st.session_state.auth = True
    if st.session_state.get('auth'):
        st.success("Authenticated")

if st.session_state.get('auth'):
    st.title("🦀 XClaw Dashboard - Terminal First + Multi-Access")
    col1, col2 = st.columns(2)

    with col1:
        st.header("🌐 Web Research")
        query = st.text_input("Query")
        if st.button("Swarm Crawl"):
            swarm = CrawlerSwarm()
            result = swarm.research_task(query)
            st.write(result)

    with col2:
        st.header("📱 Telegram / CLI")
        if st.button("Launch Telegram Bot"):
            st.info("Set TELEGRAM_TOKEN & run: streamlit run XClaw/telegram_bot.py")
        if st.button("Open CLI"):
            st.code("python XClaw/cli.py", language="bash")

    st.header("🔌 Kali / IoT Devices")
    device = st.selectbox("Device", ["Kali", "Pi", "ESP32"])
    cmd = st.text_input("Command")
    if st.button("Execute"):
        if device == "Kali":
            # Via bridge
            st.write(bridge.kali_tool_remote(cmd))
        elif device == "Pi":
            st.write(bridge.ssh_execute_pi(cmd))

    st.header("🚀 Production Status")
    st.metric("Agents Active", "20/50")
    st.metric("Kali Tools", "500+ Ready")

