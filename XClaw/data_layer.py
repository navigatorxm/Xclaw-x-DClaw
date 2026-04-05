import requests
from bs4 import BeautifulSoup
from shared.utils import log_task, load_config

config = load_config('../../config/xclaw_config.yaml')

class DataLayer:
    def __init__(self):
        self.session = requests.Session()

    def crawl_url(self, url: str) -> str:
        """Deep crawl with BS4."""
        log_task(f'Crawling {url}', 'XClaw')
        resp = self.session.get(url)
        soup = BeautifulSoup(resp.text, 'html.parser')
        return soup.get_text()[:5000]  # Truncate for now

    def research(self, query: str) -> dict:
        """Market/business research."""
        # Placeholder: Google/Bing API or scrape
        return {"query": query, "insights": f"Deep data on {query}"}

data_layer = DataLayer()

