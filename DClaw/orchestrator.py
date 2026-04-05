import yaml
from shared.comms import delegate_task
from shared.utils import load_config, log_task
from DClaw.agents.manager_agent import ManagerAgent

config = load_config('../config/dclaw_config.yaml')

class DClawOrchestrator:
    def __init__(self):
        self.config = config
        self.manager = ManagerAgent()

    def delegate_to_xclaw(self, task_desc: str, data: dict):
        """Delegate to XClaw."""
        task = {
            'id': 'task_1',
            'action': task_desc,
            'data': data,
            'claw_from': 'DClaw',
            'claw_to': 'XClaw'
        }
        log_task(f'Delegating: {task_desc}', 'DClaw')
        return delegate_task(task)

    def run_orchestration(self, business_goal: str):
        """Full flow."""
        # Analyze goal, delegate research
        research_data = self.delegate_to_xclaw('research', {'goal': business_goal})
        # Process results
        return self.manager.process_results(research_data)

orchestrator = DClawOrchestrator()

