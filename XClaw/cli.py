#!/usr/bin/env python
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from XClaw.data_layer import DataLayer
from XClaw.agents.crawler_swarm import CrawlerSwarm
from shared.utils import log_task

console = Console()

def main():
    console.print(Panel("🦀 XClaw Terminal CLI - Kali/IoT Focus", style="bold cyan"))
    
    while True:
        query = Prompt.ask("Enter research query (or 'quit')")
        if query.lower() == 'quit':
            break
        
        log_task(f'CLI research: {query}', 'XClaw')
        swarm = CrawlerSwarm()
        result = swarm.research_task(query)
        
        table = Table(title="Results")
        table.add_column("Insight", style="cyan")
        table.add_row(str(result))
        console.print(table)

if __name__ == "__main__":
    main()

