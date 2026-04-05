# XClaw Agents Init — lazy imports to avoid hard crewai/langchain dependency at startup
def get_crawler_swarm():
    from .crawler_swarm import CrawlerSwarm
    return CrawlerSwarm

def get_execution_agent():
    from .execution_agents import ExecutionAgent
    return ExecutionAgent

