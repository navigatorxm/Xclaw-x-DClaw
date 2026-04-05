import json
from typing import Dict, Any
from fastapi import FastAPI, BackgroundTasks
from pydantic import BaseModel

def _get_redis():
    try:
        import redis
        return redis.Redis(host='localhost', port=6379, db=0)
    except ImportError:
        return None

r = _get_redis()

class Task(BaseModel):
    id: str
    action: str
    data: Dict[str, Any]
    claw_from: str
    claw_to: str

app = FastAPI()

@app.post("/delegate")
async def delegate_task(task: Task, background_tasks: BackgroundTasks):
    """Delegate task via Redis queue."""
    task_dict = task.dict()
    r.lpush(f'queue:{task.claw_to}', json.dumps(task_dict))
    background_tasks.add_task(process_queue, task.claw_to)
    return {"status": "delegated", "task_id": task.id}

def process_queue(claw: str):
    """Process incoming queue."""
    while True:
        task_json = r.brpop(f'queue:{claw}', timeout=1)
        if task_json:
            task = json.loads(task_json[1])
            # Handle task (placeholder)
            print(f"[{claw}] Processing: {task['action']}")

