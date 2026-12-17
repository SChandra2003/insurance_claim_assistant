
## Resuming interrupted workflows

The claims agent, claim assessment and supervisor workflows save LangGraph state
to `storage/checkpoints.sqlite3`. Keep this directory on persistent local disk
and protect it like the conversation database. Checkpoints contain messages and
claim data and have no automatic expiry. Run one API worker for duplicate-request
locking.

In Streamlit, select **Resume from checkpoint** after a failure. Keep the same
browser session and leave a failed claim submission unchanged. Streamlit holds
pending request IDs in session state, so resetting the UI loses those IDs.

For API clients calling `/claims/agent`, `/claims/assess`, `/claims/supervisor` or
`/claims/submit-request`, generate a new UUID in the JSON field `run_id` before
each new operation. Also supply a stable `session_id` for chat. Save these values
before sending so a lost connection or server crash is recoverable. Retry with
the same endpoint and identical payload. If IDs were omitted, handled workflow
errors return `X-Run-ID` and, for chat, `X-Session-ID` headers. A completed run
returns its saved result. A different payload starts a different workflow.

Built-in TimeoutError and ConnectionError exceptions get up to three attempts.
Other exceptions or exhausted retries require another request. The failed node
starts again from its input. Keep external writes idempotent since a crash before
checkpointing may repeat them. The approval queue and decisions are stored in `storage/reviews.sqlite3`.
