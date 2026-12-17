"""One persistent LangGraph thread per workflow request."""
import hashlib
import json
from pathlib import Path
from threading import Lock
from uuid import uuid4

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import RetryPolicy

DB_PATH = Path("storage/checkpoints.sqlite3")
# Serialize duplicate submissions within the API process.
_LOCKS = [Lock() for _ in range(64)]
TRANSIENT_RETRY = RetryPolicy(max_attempts=3, retry_on=(TimeoutError, ConnectionError))


def thread_key(workflow, payload):
    data = json.dumps([workflow, payload], sort_keys=True)
    return hashlib.sha256(data.encode()).hexdigest()


class DurableWorkflow:
    def __init__(self, builder):
        self.builder = builder

    def invoke(self, inputs, *, thread_id=None):
        thread_id = thread_id or uuid4().hex
        config = {"configurable": {"thread_id": thread_id}}
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        with _LOCKS[hash(thread_id) % len(_LOCKS)], SqliteSaver.from_conn_string(str(DB_PATH)) as saver:
            graph = self.builder.compile(checkpointer=saver)
            snapshot = graph.get_state(config)
            if snapshot.created_at:
                if not snapshot.next:
                    print("[Workflow] Reusing completed checkpoint. No new model call.", flush=True)
                    return snapshot.values
                # Resume pending tasks without adding the original input twice.
                inputs = None
            return graph.invoke(inputs, config, durability="sync")
