from crewai import Agent, Task, Crew
from langchain_openai import ChatOpenAI  # Assumes OPENAI_API_KEY
from XClaw.data_layer import DataLayer
from shared.utils import log_task

llm = ChatOpenAI(model="gpt-4o-mini")

class CrawlerSwarm:
    def __init__(self, num_agents: int = 5):
        self.data_layer = DataLayer()
        self.agents = [
            Agent(
                role=f'Crawler #{i}',
                goal=f'Crawl and extract data from web sources',
                backstory=f'You are a fast web crawler in XClaw swarm.',
                llm=llm,
                verbose=True
            ) for i in range(num_agents)
        ]

    def research_task(self, query: str):
        log_task(f'Swarm research: {query}', 'XClaw')
        task = Task(
            description=f'Use data_layer to research {query}. Proliferate if needed.',
            agent=self.agents[0],
            expected_output='Research summary'
        )
        crew = Crew(agents=self.agents, tasks=[task])
        return crew.kickoff()

# Usage
swarm = CrawlerSwarm()

