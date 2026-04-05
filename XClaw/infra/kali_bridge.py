import docker
import subprocess
from typing import List
from shared.utils import log_task

client = docker.from_env()

class KaliBridge:
    def __init__(self, container_name: str = 'xclaw_kali'):
        self.container = client.containers.get(container_name)

    def execute_tool(self, tool: str, args: List[str] = None) -> str:
        """Execute Kali tool."""
        log_task(f'Executing {tool} {" ".join(args or [])}', 'XClaw')
        cmd = ['/bin/bash', '-c', f'{tool} {" ".join(args or [])}']
        exec_result = self.container.exec_run(cmd)
        return exec_result.output.decode()

    def list_tools(self) -> List[str]:
        """List available tools."""
        result = self.execute_tool('ls', ['/usr/bin/'])
        return [line.strip() for line in result.split('\n') if line.strip()]

# Example usage
bridge = KaliBridge()

