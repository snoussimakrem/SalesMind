# SalesMind

Paste an English mock call, inspect its intent, budget and objection, and save the follow-up draft after review. Repeat with the same customer ID to retrieve similar prior notes. Browser dictation appears only where supported and may use an external speech service.

The default classifier uses rules and evidence spans. Optional LLM function calling proposes a structured follow-up with a transcript quote. Memory uses character n-grams or, with sentence-transformers installed, a local embedding model specified by MEMORY_MODEL. An exact customer filter runs before similarity search. No email is sent. POST /approve consumes a draft_id once. GET /crm/{customer} returns approved history. SQLite stores transcripts including pending drafts at STORE (default demo.sqlite).

The local benchmark uses 2,000 simulated conversations with 20 intent templates and four budget patterns. Macro F1 and exact budget accuracy are template diagnostics, not live call performance. It excludes audio recognition and external models.

## Architecture

```mermaid
flowchart TD
Transcript --> Extract[Intent and fields]
History[(Approved CRM notes)] --> Memory[Customer-scoped retrieval]
Extract --> Draft[Follow-up draft]
Memory --> Draft
Draft --> Review[Human review]
Review --> History
```

Drafts are saved separately from approved records. Only the reviewed draft is added to CRM history. The classifier and mock CRM run locally.

## Run on Ubuntu

Use Python 3.12 from the repository root. On Ubuntu, uv can also create the environment with uv venv --python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python evaluate.py
python -m uvicorn app:app --port 8514
```

Open http://127.0.0.1:8514 or /docs for the API. In another terminal:

```bash
curl -s http://127.0.0.1:8514/run -H 'Content-Type: application/json' -d '{"customer":"DEMO-31","transcript":"Please quote glass coverage. Budget is 600."}'
```

Alternatively build with Docker:

```bash
docker build -t salesmind .
docker run --rm -p 127.0.0.1:8514:8000 salesmind
```

## MCP tool

Launch python tools_server.py from this directory with the same virtual environment as a stdio MCP server. Configure your MCP client to use the absolute Python executable and script paths and the repository root as cwd. The tool accepts a request object matching the API example. The tool does not grant approval.

## Optional model integration

The service runs offline by default. Set ENABLE_LLM=1, LLM_URL to a complete OpenAI-compatible chat completions endpoint supporting function calls, LLM_MODEL to its model identifier and LLM_KEY if needed. This sends mock context to that endpoint. Set environment variables in your shell, never commit credentials. Invalid responses fall back to the local path. Review all model drafts.

## Local benchmark

These are measured results on synthetic fixtures, not the original CV target KPIs. No real-world business impact or production accuracy is claimed.

```json
{
  "mock_calls": 2000,
  "unique_intent_templates": 20,
  "macro_f1": 0.8155839120523611,
  "budget_accuracy": 0.7425
}
```

This is a single-user portfolio demo using fictional data. Keep it on localhost. There is no authentication or tenant isolation. External model integrations and Docker builds require separate validation. The included GitHub Actions workflow runs the API tests on push and pull request.
