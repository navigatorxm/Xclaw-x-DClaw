from setuptools import setup, find_packages

setup(
    name="xclaw-dclaw",
    version="1.0.0",
    description="XClaw x DClaw — Superpowered Multi-Agent Swarm Framework",
    author="NEXUS-01 / Dr.DJ",
    packages=find_packages(exclude=["tests*", "xclaw_ref*"]),
    python_requires=">=3.11",
    install_requires=[
        "fastapi>=0.115.0",
        "uvicorn[standard]>=0.30.6",
        "httpx>=0.27.2",
        "pydantic>=2.9.2",
        "pyyaml>=6.0.2",
        "python-dotenv>=1.0.1",
        "rich>=13.9.1",
        "beautifulsoup4>=4.12.3",
        "requests>=2.32.3",
    ],
    extras_require={
        "agents": [
            "langchain>=0.3.1",
            "langchain-openai>=0.2.1",
            "langgraph>=0.2.5",
            "crewai>=0.51.1",
        ],
        "telegram": ["python-telegram-bot>=21.5"],
        "iot":      ["paho-mqtt>=1.6.1", "paramiko>=3.5.0"],
        "tui":      ["textual>=0.86.1"],
        "all": [
            "langchain>=0.3.1", "langchain-openai>=0.2.1",
            "langgraph>=0.2.5", "crewai>=0.51.1",
            "python-telegram-bot>=21.5",
            "paho-mqtt>=1.6.1", "paramiko>=3.5.0",
            "textual>=0.86.1", "redis>=5.0.8",
            "docker>=7.1.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "xclaw=XClaw.main:main",
            "dclaw=DClaw.main:main",
        ],
    },
)
