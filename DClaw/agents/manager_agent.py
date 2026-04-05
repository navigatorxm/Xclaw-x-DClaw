from crewai import Agent, Task, Crew
from langchain_openai import ChatOpenAI
from DClaw.orchestrator import DClawOrchestrator
from shared.utils import log_task

llm = ChatOpenAI(model="gpt-4o-mini")

class ManagerAgent(Agent):
    def __init__(self):
        super().__init__(
            role='DClaw Manager',
            goal='Delegate high-level tasks to XClaw swarm',
            backstory='You orchestrate business/marketing strategies with data from XClaw.',
            llm=llm,
            verbose=True
        )
        self.orchestrator = DClawOrchestrator()

    def process_results(self, xclaw_data: dict):
        """Process XClaw results into strategy."""
        log_task('Processing results', 'DClaw')
        task = Task(
            description=f'Analyze {xclaw_data} and generate business insights.',
            agent=self,
            expected_output='Strategic recommendations'
        )
        crew = Crew(agents=[self], tasks=[task])
        return crew.kickoff()

# Usage
manager = ManagerAgent()

