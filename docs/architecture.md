# OpsPilot AI Architecture Notes

## Investigation lifecycle

1. An incident is stored with a service, severity, status, and creation timestamp.
2. Logs, metrics, and deployment events are associated with the incident or affected service.
3. The LangGraph investigation workflow runs source-specific analysis and assembles structured evidence.
4. Evidence-quality assessment reports completeness, freshness, relevance, conflicts, and limitations.
5. Hypothesis evaluation matches observations to infrastructure, application, or deployment hypotheses.
6. Confidence calibration adjusts heuristic confidence using evidence quality and contradictions.
7. The remediation service creates advisory next steps and explicitly preserves limitations.
8. The evaluation service checks evidence-source coverage, evidence-string traceability, and contradiction awareness.

## Runbook retrieval lifecycle

1. A Markdown/plain-text runbook is ingested with title, service, and source metadata.
2. The service splits content into overlapping word windows and persists chunks.
3. A query is tokenized and ranked using BM25 over the stored chunks.
4. The top passages are returned with runbook title and chunk index.
5. If `RAG_USE_LLM=true` and Ollama is reachable, the local model generates an answer constrained to retrieved excerpts. If not, the service returns the extractive passages.

The current retrieval implementation is BM25 lexical retrieval. Embedding-based retrieval can be added later without changing the runbook API contract.

## Remediation state machine

```text
PENDING_APPROVAL ── approve ──> APPROVED ── start ──> IN_PROGRESS
        │                                               │
        └── reject ──> REJECTED                         ├──> SUCCEEDED
                                                        ├──> FAILED
                                                        └──> INCONCLUSIVE
```

Terminal states cannot be reopened by the current service. Completion requires an outcome note. Before/after metric dictionaries can be recorded for later analysis. The service never executes the proposed action.

## MCP boundary

The MCP stdio server wraps selected OpsPilot service functions. It exposes investigation, advisory recommendation, runbook search, and pending-remediation recording. The pending-remediation tool creates a database record only; approval and execution remain explicit human/API workflow steps.

## Evaluation boundary

The evaluation endpoint reports:

- Evidence coverage: fraction of log, metric, and deployment evidence types present.
- Grounding ratio: fraction of supporting evidence strings matching structured observations.
- Contradiction awareness: fraction of hypotheses with contradiction evidence or score.
- Average hypothesis confidence and count of high-confidence hypotheses that also have contradictions.

These checks assess traceability and workflow quality, not ground-truth cause accuracy, precision/recall, or statistical calibration.

## Operational controls

The API emits request IDs and request duration/status logs. Database schema changes are managed by Alembic. Docker Compose provides a local PostgreSQL and API stack. Authentication and role-based approval are intentionally not represented as complete; add them before any shared or production deployment.
