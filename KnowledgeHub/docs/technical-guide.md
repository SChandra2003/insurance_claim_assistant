# KnowledgeHub
## Motor insurance claim assessment

**Technical guide for project presentation, evaluation and specialist discussion**

KnowledgeHub helps a claims team answer three different questions. What does the customer's record say? What does the applicable wording require? What amount should a reviewer consider? Each question needs a different kind of evidence. The project combines structured lookups, document search and a human review queue in a Python application built around synthetic motor claims.

### The problem with a manual review

In a typical manual assessment, a handler registers the loss, identifies the vehicle and policy, and compares the incident date with the period of cover. They check exclusions and endorsements, examine the incident description and supporting evidence, and compare the reported damage with repair costs. A reviewer resolves discrepancies, records the decision and communicates the outcome. The exact process varies by insurer.

Consider a cracked windscreen. The claim form may contain an estimate, a policy schedule may list a deductible, and a separate standard operating procedure (SOP) may specify which photographs are required. None of those documents alone establishes how much to reimburse.

| Manual difficulty | Consequence for the reviewer |
|---|---|
| Records, policy wording and procedures live in different places | Repeated searches make it easy to miss a condition or consult the wrong record. |
| Photographs and descriptions vary in completeness | An unclear image or missing view can trigger another round of requests. |
| Reported damage and repair calculations differ | Without a breakdown, the reviewer cannot explain the discrepancy. |
| Decisions pass between people | A later reviewer needs the source, reasoning, amount and current status. |

### Proposed solution

Use tools for facts and arithmetic, retrieval-augmented generation (RAG) for explaining written guidance, and a review queue for human judgment. The application offers these as separate workflows. A submission does not automatically execute every assessment tool.

> **Decision boundary** — KnowledgeHub assists assessment. Its admin screen records reimbursement decisions. It does not inspect uploaded photographs, authorize repairs, transfer money or update the original synthetic claim record.

**Reading guide** · Capabilities and architecture, pp. 2–3 · Retrieval, pp. 4–5 · Agents and rules, pp. 6–7 · Interface and API, pp. 8–9 · Monitoring and stack, pp. 10–11 · Challenges, evaluation and demo, pp. 12–14.

## Implemented capabilities

The quickest way to choose a workflow is to identify the evidence the answer needs. A policy document describes a general condition. A claim record identifies an incident. A reimbursement review records a person's decision.

| Capability | What the application does | Why it matters |
|---|---|---|
| Account and claim association | Checks that a user-supplied claim ID exists at signup and stores it with the account. | Gives the interface a starting claim for chat, submission and status. |
| Claims chat | Selects claim, policy and repair tools and lists records consulted for the current turn. | Lets a user ask a focused question without reading raw JSON. |
| Document questions | Searches indexed passages and returns an answer with references and source content. | Gives a reviewer a way to check the wording behind a statement. |
| Follow-up questions | Stores conversation turns and rewrites dependent questions for search. | A phrase such as “Which photos?” can retain its accident context. |
| Rule-based assessment | Tests policy conditions and computes an indicative repair cost on eligible branches. | Repeats the same checks and arithmetic for identical inputs. |
| Planning | Returns one to three proposed tool actions with reasons. | Makes the proposed approach available for inspection before execution. |
| Specialist routing | Selects a policy specialist, evidence specialist or both. | Separates payment conditions from proof requirements. |
| Submission and review | Saves a pending summary, reviewer details, notes, decision and applicable amount. | Keeps generated guidance separate from a recorded decision. |
| Dashboard and status | Shows review outcomes to the user and reviewer-specific totals to admins. | Makes the latest stored decision visible without rerunning an LLM. |
| Recovery and monitoring | Saves graph progress, logs execution and switches RAG providers on failure. | Helps distinguish an interrupted request from a completed or repeated one. |

> **What “evidence assessment” means here** — The specialist retrieves instructions about what a claimant should supply. A human still needs to establish whether the actual evidence is genuine, readable, complete and relevant.

## System architecture

Streamlit handles interaction. FastAPI validates requests and selects a workflow. LangGraph coordinates stateful steps where a request may branch or resume. A direct knowledge query uses a LangChain pipeline without starting a graph.

```text
User or admin → Streamlit → HTTP / JSON → FastAPI + Pydantic
                                              │
  Knowledge query  ←──────────────────────────┤
    └─ Dense search → Chroma → Gemini / Groq  │
                                              │
  Claims workflows ←──────────────────────────┤
    ├─ Fixed graph → rule and repair tools    │
    ├─ Chat graph → Gemini → tools → JSON     │
    └─ Supervisor → policy / SOP retrieval    │
                     └─ Submission → review   │
                                              │
  Review routes    ←──────────────────────────┘
    └─ Create, list or decide → SQLite
```

The diagram groups dependencies. Only the fixed assessment and tool agent read the structured records through tools. Specialists use the knowledge pipeline. The submission endpoint takes the specialist output and writes a review.

### Where information lives

| Store | Responsibility and lifetime |
|---|---|
| `data/raw/` and `data/metadata/` | Policy wording, operating procedures, historical examples and the catalogue used during ingestion. |
| `data/synthetic_db/` | Ten claims, ten policies, a training rate card and a coverage rules file. The policy tool implements conditions in Python. |
| `storage/chroma_db/` | Persistent collection named `knowledgehub` with passage text, vectors and metadata. |
| `storage/users.db` | Account, password hash, role and associated claim ID. |
| `storage/conversations.sqlite3` | Questions, answers and identifiers used to avoid duplicate claims chat turns. |
| `storage/checkpoints.sqlite3` | LangGraph state for interrupted and completed workflow requests. |
| `storage/reviews.sqlite3` | A JSON item per review ID, updated with the latest decision. |
| API process memory | Most recent 200 audit events. A process restart clears them. |

**External dependency** · Google handles embeddings. RAG generation can send the same instructions, history and passages to either configured provider. Use synthetic material for demonstrations.

## RAG workflow · Preparing the knowledge base

Retrieval-augmented generation gives a language model selected passages at question time. The first phase prepares those passages offline so that a question does not require rereading every file.

### 1 · Load and identify documents

`scripts/ingest_all.py` recursively finds PDF and TXT files under `data/raw/`. PyPDFLoader reads PDFs and TextLoader reads UTF-8 text. The catalogue describes 19 logical documents represented by 38 files, including text mirrors.

| Source type | Catalogue entries | Access label | Typical question |
|---|---:|---|---|
| policy | 6 | shared | Which exclusions apply to own damage? |
| sop | 5 | shared | Which photographs are required? |
| historical_claim | 8 | claims_reviewer | What happened in a previous example? |

### 2 · Attach metadata

The normalizer matches the file name to the catalogue, accounting for a duplicate-download suffix such as ` (1)`. It carries forward source information, page details and catalogue fields. A missing match or invalid access label raises an error. If any file fails during loading or normalization, the batch script stops before indexing.

### 3 · Split text

RecursiveCharacterTextSplitter uses a target size of **500 characters** with **100 characters of overlap**. This keeps nearby text available when a condition crosses a boundary. Overlap and mirrored files can also produce repeated passages, reducing the variety of evidence in the top results.

### 4 · Embed and persist

Google's `gemini-embedding-001` converts chunks into numeric vectors. The indexer adds them to Chroma in groups of 20, pausing 15 seconds between groups to reduce bursts of API traffic. Query-time retrieval opens the same collection with the same embedding model.

> **Indexing caveat** — The script adds documents without stable chunk IDs or a collection reset. Repeated ingestion can duplicate content. Check the existing collection before running the script again.

**Separate ingestion path** · `scripts/ingest_synthetic_db.py` can add JSON records with source type `synthetic_db` and access label `internal`. This is optional. The three structured tools read JSON directly and work independently of that index.

## RAG workflow · From question to citation

**Entry point** · `POST /knowledge/ask` calls `rag/chain.py → generate_answer`. The policy and evidence specialists also call this function with a fixed document type.

### Follow a question through the pipeline

1. **Load scoped memory.** The conversation key combines scope, session ID, access level and source type. SQLite returns the first turn and the latest 20 turns, without repeating overlapping rows.
2. **Clarify the search.** With history, an LLM rewrites the latest question into a standalone query. Without history, the original question goes directly to retrieval. The rewrite is a search aid.
3. **Filter and retrieve.** The dense retriever embeds the query and asks Chroma for up to ten passages with a relevance threshold of 0.8. A shared request sees shared records. Other levels include shared plus the requested label. An optional type filter selects policy, SOP or historical claim material.
4. **Build one prompt.** Each passage receives a tag such as `[D1]`, a source label and its content. The prompt includes this context, history and the original question. It instructs the model to use current passages for insurance facts, ignore instructions embedded in evidence and acknowledge missing information.
5. **Generate and resolve references.** The model chooses tags. Python removes out-of-range numeric tags, groups identical labels and builds numbered references. Labels use the actual filename and available page, version or record information.
6. **Save and return.** Successful answers enter memory. The API returns the session ID, answer, search question, citations and raw sources. Each citation maps to zero-based positions in the returned sources.

### Example a trainer can verify

Ask “What photographs should be collected for accident damage?” The expected source in evaluation case Q02 is **SOP-002**. Its text calls for available views of all four sides, close-ups with a wider reference view and linkage to the correct claim ID. Compare each generated statement with the returned passage.

A follow-up such as “What if the damage is unclear?” should trigger rewriting. Inspect `search_question` to see whether it retains the accident context.

> **Interpretation** — A reference confirms that a selected passage exists. The citation formatter cannot establish that every sentence follows from it. A score of 0.8 is a retrieval cutoff, never a probability of coverage.

## Agentic AI workflows

Agentic behavior here means that a model can choose a tool or specialist based on the request. The code limits these choices and controls workflow transitions.

### Claims chat · Choosing tools

`POST /claims/agent` loads prior questions and answers, adds the latest user message and starts the agent graph. Gemini receives a system instruction and three tool definitions.

| Tool | Input → result |
|---|---|
| `get_claim_details` | Claim ID → matching record or CLAIM_NOT_FOUND. |
| `lookup_policy_coverage` | Policy number, incident date and damage type → rule outcome and available policy details. |
| `calculate_repair_estimate` | Vehicle type, damage type and severity → itemized training estimate in INR. |

If Gemini requests tools, LangGraph dispatches each call as a separate task and returns the results to the model. Independent calls can run together. A dependent check must wait for the missing facts. The loop ends on a final answer or a five-round limit. The API counts model messages containing tool calls, so one round can include several calls.

The response lists records from successful tool results in the current turn. This differs from passage citations. Conversation history can clarify a reference but cannot establish a claim fact.

### Supervisor · Choosing specialists

`POST /claims/supervisor` asks Gemini to classify the request. An unclear request or unexpected label defaults to policy.

| Selected worker | Execution order | Output |
|---|---|---|
| policy | Policy RAG | Guidance on eligibility, limits or exclusions. |
| evidence | SOP RAG | Guidance on documents and proof. |
| both | Policy RAG → SOP RAG → merge | Two labeled sections joined by Python. |

The supervisor uses the workflow thread as the session and requests internal access. The evidence worker adds an evidence suffix. The specialist search receives the request text, without automatic injection of the matching structured claim or policy schedule.

**Planner** · `POST /claims/plan` uses structured output to return one to three allowed actions and reasons. It executes no tools. The chat and submission endpoints do not automatically run this planner.

## Deterministic assessment · A worked claim

`POST /claims/assess` runs a fixed LangGraph workflow. It needs neither generative reasoning nor document retrieval. Its value is reproducibility. A trainer can inspect each decision and recalculate the amount.

### Rule order

| Check | Outcome when triggered |
|---|---|
| Claim lookup fails | Stop before policy lookup. |
| Incident outside the effective period | PERIOD-001 · not_covered |
| Incident on or after effective cancellation | CANCEL-001 · not_covered |
| Third-party-only policy for own damage | TP-OWN-001 · not_covered |
| Engine failure or wear and tear | WEAR-001 · not_covered |
| No listed exclusion fires | OD-ACC-001 · needs_review |

The graph skips repair estimation for `not_covered`. A missing policy or invalid incident date produces a different status. The current route still attempts an estimate in those cases. A cost result must never be interpreted as evidence of eligibility.

### CLM-1001 · Windscreen damage

The synthetic record describes a minor windscreen crack on a sedan on 10 February 2026. POLICY-5001 is comprehensive and runs through calendar year 2026. The policy tool returns **needs_review**. The following calculation uses rate card RC-2026-01.

| Component | Calculation | INR |
|---|---|---:|
| Parts | Glass 8,500 + adhesive 900 | 9,400 |
| Labour | 2 hours × 1,000 | 2,000 |
| Severity-adjusted subtotal | (9,400 + 2,000) × 0.75 | 8,550 |
| Training tax assumption | 8,550 × 0.18 | 1,539 |
| **Indicative repair total** | **8,550 + 1,539** | **10,089** |

The claim record carries **INR 12,000** as estimated damage. That amount pre-fills the admin screen. The rate-card tool independently returns **INR 10,089**. The recorded deductible of INR 2,000 is available for review and is not subtracted by the repair calculator.

> **Comparison case** — CLM-1002 returns TP-OWN-001. The assessment stops before repair estimation. This rule outcome does not create or reject a reimbursement review.

## Frontend workflow · From login to decision

The Streamlit application talks to FastAPI using Requests. The sidebar defaults to `http://localhost:8000` and accepts a configurable URL. GET requests use a 60-second timeout and POST requests use 120 seconds. Multiple model calls can exceed a single frontend wait.

### User journey

1. **Register or sign in.** User signup checks for an existing synthetic claim ID. Login returns the username, role and associated claim. Streamlit keeps the active account and navigation in session state.
2. **Ask a question.** The chat screen tracks conversation IDs and checks recognizable claim and policy identifiers against the user's record. It prefixes the registered claim ID and sends the message to the tool agent. The chat screen does not call the general document endpoint.
3. **Submit a request.** The user describes the incident and requested guidance. The UI sends the claim ID, text and run ID. The backend runs the supervisor, stores a pending review and returns the worker, summary and review ID.
4. **Check status.** The UI fetches reviews and selects those matching the registered claim. Users see the status, assessment and any reviewer notes. Only the dashboard displays the approved amount.

### Admin journey

The dashboard shows requests received, approvals and rejections by the current reviewer, and their total approved amount. It loads recorded damage estimates from the claim list for pending reviews. If that lookup fails, the reviewer can enter an amount manually.

The reviewer reads the summary, checks the underlying records and can change the amount or enter notes. Approve and reject buttons submit the decision. The API requires a positive amount with at most two decimal places for approval. Rejection clears the amount.

```text
Request → specialist summary → pending review
    ├─ Approve → save amount and decision → refresh user status
    └─ Reject  → clear amount and save decision → refresh user status
```

The API also accepts `amended`. The dashboard offers approval and rejection. The review store updates the latest item in place. The user status screen reads that item independently of the claim's original registration status.

> **Human control** — The intended decision maker is the admin reviewer. The current API relies on submitted reviewer details and does not enforce that role on the decision route. Treat the interface as a training workflow.

## Backend workflow · API reference

FastAPI registers six route groups in `api/main.py`. Pydantic models validate request fields and shape responses. Interactive API documentation is available at `/docs` on the running backend.

| Method and route | Purpose and result |
|---|---|
| GET /health | Reports API availability. It does not probe model providers or the index. |
| POST /auth/signup · /auth/login | Create an account or verify credentials and return account details. |
| GET /documents/list | Lists raw filenames, categories, paths and sizes. Presence here does not prove successful indexing. |
| POST /knowledge/ask | Returns a grounded answer, search query, references, sources and session ID. |
| GET /claims/list/all | Returns synthetic claim records used for dashboard estimates. |
| GET /claims/{claim_id} | Fetches one record. An unknown ID returns HTTP 404. |
| POST /claims/assess | Returns claim details, a rule outcome and an optional estimate. |
| POST /claims/agent | Returns a reply, session ID, tool round count and records consulted. |
| POST /claims/plan | Returns proposed actions and reasons. |
| POST /claims/supervisor | Returns the selected worker and specialist response without creating a review. |
| POST /claims/submit-request | Runs specialist routing and stores a reimbursement review. |
| POST /reviews/create | Creates a pending item directly from a supplied summary and proposed action. |
| GET /reviews/pending | Returns every stored review, including completed ones. The UI filters the list. |
| POST /reviews/decide | Updates a review. Missing approval amount gives 422 and unknown review ID gives 404. |
| GET /audit/logs | Returns recent in-memory audit events in reverse order. |

### Three identifiers with different jobs

**Session ID** groups turns for conversational recall. **Run ID** identifies one workflow request and should be reused with the same payload when retrying. **Review ID** identifies the reimbursement record. The submission route derives it from the first 16 hexadecimal characters of the workflow thread hash and prefixes it with REV-.

## LLM reliability and monitoring

A **callback** observes what happens during a model call. A **fallback** gives a failed call another provider. A **checkpoint** records workflow progress. Each addresses a different failure mode.

### Provider fallback

The RAG chain uses LangChain's `with_fallbacks` around the model step. Gemini (`gemini-3.5-flash-lite`) is primary. Groq serves `llama-3.3-70b-versatile` if the primary raises an exception, including a timeout, API error or rate limit. Both use temperature zero and a configured 30-second timeout.

The formatted input is supplied to the fallback unchanged, including retrieved passages for final generation. Retrieval does not repeat during this switch. Rewriting and answering are separate invocations, so they can succeed on different providers.

If both providers fail during either call, the chain returns “Both models are unavailable. Please try again later.” with empty citations and sources. This return path skips conversation storage. An inaccurate but successful response cannot trigger exception-based fallback.

**Scope** · Google embeddings, supervisor routing, planning and tool chat have no Groq fallback. Client setup failures occur before the invocation handlers. The system still depends on Google services.

### Reading the FastAPI terminal

The callback in `observability/tracing.py` tracks start time by run ID and prints model metadata when available, completion or failure, elapsed seconds and reported input, output and total tokens. Generation is labeled separately. An illustrative sequence is shown below.

```text
[LLM] Execution started
[LLM] Model: Answer generation using Gemini gemini-3.5-flash-lite
[LLM] Execution failed: TimeoutError: ...
[LLM] Execution started
[LLM] Model: Answer generation using Groq llama-3.3-70b-versatile
[LLM] Execution completed
```

The logger does not deliberately print prompt or answer bodies. The policy specialist separately prints the question, session and access level. Exceptions and some audit details can contain request text. Review logs before sharing them.

**Audit events** · API handlers record UTC timestamp, action, detail and status. Some include IDs, counts or the first 50 characters of a request. A normal error string returned by RAG can still yield a successful API audit event.

## Technology stack and project map

| Layer | Technology in the implementation | Purpose |
|---|---|---|
| Runtime | Python 3.10 in the inspected environment | Application, scripts and tests. |
| Interface | Streamlit, Requests | Interactive forms, chat, sessions, dashboard and HTTP calls. |
| API | FastAPI, Uvicorn, Pydantic | Routes, ASGI serving, input validation and structured outputs. |
| Model integration | LangChain Core, Google GenAI and Groq integrations | Templates, parsers, tools, provider fallback and callbacks. |
| Orchestration | LangGraph, SQLite checkpointer | Conditional transitions, tool dispatch, retries and recovery. |
| Document processing | LangChain Community, pypdf, text splitters | PDF and text extraction, recursive chunking. |
| Vector search | Google embeddings, langchain-chroma, ChromaDB | Persistent dense index and filtered similarity search. |
| Application data | SQLite, JSON, Decimal | Durable records, synthetic inputs and reimbursement precision. |
| Configuration and tests | python-dotenv, pytest, unittest.mock | Local credentials and repeatable checks with simulated dependencies. |

### Finding the implementation

Paths below are relative to `motor/KnowledgeHub/`. Python packages live under `src/knowledgehub/`.

- **streamlit_app.py** contains the user and reviewer screens. **api/** contains routing, review storage and audit helpers. **schemas/** defines the API data contracts.
- **ingestion/** loads and indexes content. **retrieval/dense.py** applies search filters. **rag/** assembles prompts, generates answers and resolves references.
- **agents/** contains the planner, model bindings, coordinator and specialists. **workflows/** defines graphs, state and checkpoints. **tools/** contains the three structured operations.
- **memory/** holds conversation persistence. **observability/tracing.py** handles model events. **scripts/** contains ingestion, comparison and evaluation utilities.
- **data/** holds synthetic inputs and evaluation cases. **storage/** holds local runtime data. **tests/unit/** contains the automated suite. **docs/** includes the earlier chunking and vector-store notes.

**Scope of the stack** · BM25, hybrid retrieval, a separate query rewriter and reranking appear in supporting code. The active knowledge chain uses dense retrieval and its own history rewrite. MCP and repository placeholders do not participate in the traced routes.

## Development challenges and responses

The implementation reveals several engineering trade-offs. The controls below are visible in the code. Their effectiveness still needs to be measured against representative cases.

| Challenge | Implemented response | Remaining risk or next check |
|---|---|---|
| RAG hallucinations | Require current context for insurance facts, request an insufficient-evidence answer and resolve passage tags locally. | Check whether each cited passage actually supports the statement. Test questions with no answer. |
| Scattered or repetitive evidence | Normalize metadata, overlap chunks and filter by source and access before answering. | PDF and TXT mirrors can crowd out distinct clauses. Compare retrieval with deduplicated sources. |
| Ambiguous follow-ups | Rewrite using scoped history and keep the original question for the final prompt. | Inspect rewrites for changed dates, claim IDs or lost qualifiers. |
| LLM outages and rate limits | Use Groq after RAG invocation failure and pace embedding batches. | A failed embedding call still prevents retrieval. Test that failure separately. |
| Incorrect arithmetic | Use rule IDs and rate-card calculations in Python. | A valid calculation may use incorrect inputs. Inspect the matched claim and policy. |
| Repeated requests | Persist graph checkpoints, reuse thread IDs and avoid duplicate review creation for the same submission. | A new run ID creates a different request. Locks are local to the API process. |
| Invisible model behavior | Log model, time, errors and token counts when available. | Terminal output and a bounded audit list cannot provide permanent decision history. |

### How recovery works

The workflow wrapper hashes the workflow name and sorted request payload, including the run ID. It opens the SQLite checkpointer and checks for prior state. A completed thread returns saved values without another model call. An interrupted thread resumes pending work without adding the original input again.

Configured nodes allow up to three attempts on Python TimeoutError or ConnectionError. The tool graph separates calls so completed sibling tasks can survive a failure. Streamlit keeps a pending request for the resume button.

> **Important failure case** — A specialist can return the friendly model error as ordinary text. The submission route can then save it as a pending summary. A reviewer should recognize missing analysis. A future change should represent that failure explicitly before queueing.

## Technical evaluation and limitations

### Local verification snapshot

**52 passed · 1 failed · 3 warnings** in the local pytest run. The suite covers authentication, chat memory, citations, graph recovery, tool behavior, specialists, the dashboard, ingestion, RAG and callback output. This snapshot measures tested behavior. It provides no live-provider accuracy or latency benchmark.

The failing case is `test_store_reload_and_filter_documents` in `tests/unit/test_vector_store.py`. A shared-policy search expects “Public policy” for the query “Private policy”. The deterministic fake embedding produces a negative relevance score for the permitted passage. The 0.8 cutoff removes it, leaving an empty result. No restricted passage was returned in that assertion.

**Recommended test improvement** · Use controlled similarity scores to test access filtering independently from threshold rejection. Add separate cases above and below the cutoff before tuning it with real questions.

### How to evaluate answer quality

The repository contains 20 golden RAG questions, seven tool cases and eight workflow scenarios. Use the expected source IDs and answer facts for manual review. Keep unanswered cases separate from questions with expected documents.

| Measure | Interpretation |
|---|---|
| Recall@4 | Fraction of expected source IDs present in the first four results. |
| MRR@4 | Mean reciprocal rank of the first expected source, with zero for a miss. |
| Faithfulness | Whether retrieved passages support the answer's factual claims. |
| Relevance | Whether the answer addresses the specific question. |
| Abstention | Whether the system acknowledges missing evidence on unanswerable questions. |

The retrieval evaluator targets hybrid search. Its builder omits access levels required by the current retrievers. The answer evaluator calls `generate_answer` without the required session and access arguments. Align these scripts with the active chain before reporting scores. No benchmark values are claimed here.

### Readiness for real claims

The demo permits role selection at signup, uses a seeded admin and simple SHA-256 password hashes, and has no server-enforced ownership or reviewer checks on sensitive routes. UI filtering and client-supplied access labels cannot establish authorization. Priorities include authenticated server-side checks, appropriate password storage, restricted origins, log redaction and durable decision history. Review both provider data flows before introducing personal information.

## Presentation and demonstration guide

### Start the local application

Run from `motor/KnowledgeHub/` with the project environment activated and dependencies installed. Configure GOOGLE_API_KEY and GROQ_API_KEY locally. Keep values off screen. Use an existing populated index for the demonstration. For a fresh collection, run `python scripts/ingest_all.py` after setting PYTHONPATH and before starting the API.

```sh
# Terminal 1 · backend and model logs
export PYTHONPATH=src
python -m uvicorn knowledgehub.api.main:app --port 8000

# Terminal 2 · user interface
python -m streamlit run streamlit_app.py

# Separate terminal · local test suite
python -m pytest -q
```

### Suggested eight-minute walkthrough

| Time | Demonstration | Point to establish |
|---|---|---|
| 0–1 min | Introduce the windscreen case and ask which amount a reviewer should trust. | A reported loss, repair estimate and decision are different values. |
| 1–3 min | In FastAPI /docs, run /claims/assess for CLM-1001 and CLM-1002. | Show the INR 10,089 calculation and the third-party exclusion branch. |
| 3–5 min | Run /knowledge/ask with the example below. Inspect the sources and terminal. | Check SOP-002, citation support and which provider handled generation. |
| 5–6 min | In user chat, ask for the registered claim's damage type. Compare records consulted with document references. | Show how tool results differ from retrieved guidance. |
| 6–8 min | Submit a synthetic request for coverage and photo requirements. Open the admin queue, inspect the summary and record a demo decision. Refresh user status. | Show specialist selection, pending review and the human decision. |

```json
{
  "question": "What photographs should be collected for accident damage?",
  "access_level": "shared",
  "source_type": "sop"
}
```

**Discussion prompt** · If the model says coverage is possible, which evidence is still missing? Ask the audience to identify the exact policy, incident facts, photographs and cost justification a reviewer would need. Close by showing where the human decision is stored.
