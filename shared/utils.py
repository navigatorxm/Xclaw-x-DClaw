import os
import yaml
import logging
from dotenv import load_dotenv

load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_config(config_path: str):
    """Load YAML config."""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)

def get_env(var: str, default=None):
    """Safe env var getter."""
    return os.getenv(var, default)

def log_task(task: str, claw: str = 'shared'):
    """Log task execution."""
    logger.info(f'[{claw}] Task: {task}')

