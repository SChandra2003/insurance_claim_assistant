from time import perf_counter

from langchain_core.callbacks import BaseCallbackHandler


class LLMLogger(BaseCallbackHandler):
    """Print model timing and usage without logging prompts or responses."""

    def __init__(self):
        self.starts = {}

    def on_llm_start(self, serialized, prompts, *, run_id, **kwargs):
        metadata = kwargs.get("metadata") or {}
        provider = metadata.get("provider", "")
        model = metadata.get("ls_model_name", "")
        name = f"{provider} {model}".strip()
        if "generation" in (kwargs.get("tags") or []):
            name = f"Answer generation using {name}"
        self.starts[run_id] = perf_counter(), name
        print("[LLM] Execution started", flush=True)

    def on_chat_model_start(self, serialized, messages, *, run_id, **kwargs):
        self.on_llm_start(serialized, messages, run_id=run_id, **kwargs)

    def _finish(self, run_id, status):
        start, name = self.starts.pop(run_id)
        elapsed = perf_counter() - start
        if name:
            print(f"[LLM] Model: {name}", flush=True)
        print(f"[LLM] {status}\n[LLM] Execution time: {elapsed:.2f} seconds", flush=True)

    def on_llm_end(self, response, *, run_id, **kwargs):
        self._finish(run_id, "Execution completed")
        usage = (response.llm_output or {}).get("token_usage")
        if response.generations and response.generations[0]:
            message = getattr(response.generations[0][0], "message", None)
            usage = getattr(message, "usage_metadata", None) or usage

        if usage:
            for label, key, fallback in (
                ("Input", "input_tokens", "prompt_tokens"),
                ("Output", "output_tokens", "completion_tokens"),
                ("Total", "total_tokens", "total_tokens"),
            ):
                count = usage.get(key, usage.get(fallback))
                if count is not None:
                    print(f"[LLM] {label} tokens: {count}", flush=True)

    def on_llm_error(self, error, *, run_id, **kwargs):
        self._finish(run_id, f"Execution failed: {type(error).__name__}: {error}")


def llm_config():
    return {"callbacks": [LLMLogger()]}
