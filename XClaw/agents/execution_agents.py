from crewai import Agent, Task, Crew
from XClaw.infra.kali_bridge import KaliBridge
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4o-mini")

class ExecutionAgent(Agent):
    def __init__(self):
        self.kali = KaliBridge()
        super().__init__(
            role='Execution Agent',
            goal='Execute tools and Kali commands',
            backstory='You bridge data to real-world execution in XClaw.',
            llm=llm,
            verbose=True,
            tools=[self.kali.execute_tool]  # CrewAI tools
        )

def spawn_execution(task_desc: str):
    agent = ExecutionAgent()
    task = Task(description=task_desc, agent=agent)
    crew = Crew(agents=[agent], tasks=[task])
    return crew.kickoff()

