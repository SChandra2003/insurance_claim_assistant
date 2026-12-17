import importlib
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool

from knowledgehub.workflows import checkpoints, claim_graph


class CheckpointTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        db = patch.object(checkpoints, "DB_PATH", Path(folder.name) / "test.db")
        db.start()
        self.addCleanup(db.stop)

    def test_resume_coverage_after_restart(self):
        with patch.object(claim_graph, "get_claim_details", wraps=claim_graph.get_claim_details) as lookup, \
                patch.object(claim_graph, "lookup_policy_coverage") as coverage:
            coverage.invoke.side_effect = [RuntimeError("offline"), {"status": "not_covered"}]
            inputs = {"claim_id": "CLM-1004"}
            with self.assertRaisesRegex(RuntimeError, "offline"):
                claim_graph.claim_graph.invoke(inputs, thread_id="one")
            restarted = checkpoints.DurableWorkflow(claim_graph.builder)
            result = restarted.invoke(inputs, thread_id="one")
            self.assertEqual(result["coverage_result"]["status"], "not_covered")
            self.assertEqual(restarted.invoke(inputs, thread_id="one"), result)
            lookup.invoke.assert_called_once()
            self.assertEqual(coverage.invoke.call_count, 2)

    def test_parallel_tools_resume_individually(self):
        calls = []

        @tool
        def lookup(key: str) -> str:
            """Look up a test value."""
            calls.append(key)
            if key == "b" and calls.count(key) == 1:
                raise RuntimeError("offline")
            return key

        model = Mock()
        model.invoke.side_effect = [
            AIMessage(content="", tool_calls=[
                {"id": key, "name": "lookup", "args": {"key": key}} for key in "ab"
            ]),
            AIMessage(content="done"),
        ]
        fake = SimpleNamespace(tools=[lookup], llm_with_tools=model)
        with patch.dict(sys.modules, {"knowledgehub.agents.tool_agent": fake}):
            module = "knowledgehub.workflows.agent_graph"
            sys.modules.pop(module, None)
            app = importlib.import_module(module).app
            inputs = {"messages": [HumanMessage(content="look up both")]}
            with self.assertRaisesRegex(RuntimeError, "offline"):
                app.invoke(inputs, thread_id="two")
            result = app.invoke(inputs, thread_id="two")
            self.assertCountEqual(calls, ["a", "b", "b"])
            self.assertEqual(model.invoke.call_count, 2)
            self.assertCountEqual([m.content for m in result["messages"] if isinstance(m, ToolMessage)], ["a", "b"])

    def test_transient_error_recovers_in_same_request(self):
        with patch.object(claim_graph, "get_claim_details") as lookup:
            lookup.invoke.side_effect = [TimeoutError(), {"error": "CLAIM_NOT_FOUND"}]
            result = claim_graph.claim_graph.invoke({"claim_id": "missing"}, thread_id="three")
            self.assertEqual(result["claim_details"]["error"], "CLAIM_NOT_FOUND")
            self.assertEqual(lookup.invoke.call_count, 2)
