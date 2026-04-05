import streamlit as st
from streamlit_aggrid import AgGrid, GridOptionsBuilder
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import yaml
import pandas as pd
from DClaw.orchestrator import DClawOrchestrator
from shared.utils import load_config

st.set_page_config(page_title="DClaw Pro Dashboard", layout="wide", page_icon="🦀")

config = load_config('../../config/dclaw_config.yaml')

# Custom CSS for Visual Heavy Design
st.markdown("""
    <style>
    .main {background-color: #0e1117;}
    .stMetric > label {color: white; font-size: 20px;}
    .stMetric > div > h3 {color: #1f77b4; font-size: 48px;}
    </style>
""", unsafe_allow_html=True)

# Auth
if 'auth' not in st.session_state:
    st.session_state.auth = False

tab1, tab2, tab3 = st.tabs(["🎯 Orchestrate", "📊 Kanban", "⚙️ Terminal"])

if tab1:
    st.header("🚀 Business Strategy Orchestrator")
    goal = st.text_area("Enter Goal")
    if st.button("Delegate to XClaw Swarm", type="primary"):
        orch = DClawOrchestrator()
        result = orch.run_orchestration(goal)
        st.success("Task Delegated!")
        st.write(result)

if tab2:
    st.header("📈 Productivity Kanban")
    # Mock data
    df = pd.DataFrame({
        'Task': ['Research Market', 'Analyze Data', 'Execute Plan'],
        'Status': ['Todo', 'In Progress', 'Done']
    })
    gb = GridOptionsBuilder.from_dataframe(df)
    gb.configure_default_column(groupable=True, value=True)
    AgGrid(df, gridOptions=gb.build())

    fig = px.bar(df, x='Task', y='Status', title="Progress")
    st.plotly_chart(fig)

if tab3:
    st.header("💻 Terminal Access")
    st.code("python DClaw/orchestrator.py --test", language="bash")

st.sidebar.metric("Tasks Delegated", "42")
st.sidebar.metric("Agents Spawned", "150")

