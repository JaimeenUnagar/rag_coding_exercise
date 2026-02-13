# Credit Card Knowledge & Recommendation Assistant

A Retrieval-Augmented Generation (RAG) system for answering credit card questions using curated policy documents. Combines hybrid retrieval (dense + sparse + rerank) with Claude-powered answer generation.

---

## Architecture Overview

```
Query → Entity Extraction → Hybrid Retrieval (pgvector + BM25) → Cohere Rerank
      → Retrieval Gate → Claude Sonnet (streaming) → Structured Answer
```

**Stack:**
- Backend: Python 3.12, FastAPI, asyncpg, pgvector (Supabase)
- Retrieval: OpenAI `text-embedding-3-small`, BM25Okapi, Cohere `rerank-english-v3.0`
- Generation: Anthropic `claude-sonnet-4-5-20250929`, SSE streaming
- Frontend: Next.js 16 (App Router), TypeScript, Tailwind v4
- Dataset: 22 credit cards across Amex, Chase, Citi, Bank of America, Wells Fargo

---

## Prerequisites

- Python 3.12+
- Node.js 18+
- A [Supabase](https://supabase.com) project with the `vector` extension enabled
- API keys: OpenAI, Anthropic, Cohere
- AWS S3 bucket containing card PDFs (see folder structure below)

---

## 1. Environment Setup

```bash
# Clone and enter the project
cd rag_coding_exercise

# Create and activate Python virtual environment
python -m venv venv
source venv/bin/activate          # macOS/Linux
# venv\Scripts\activate           # Windows

# Install Python dependencies
pip install -r requirements.txt
```

Copy and fill in environment variables:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
COHERE_API_KEY=...

SUPABASE_URL=https://<project>.supabase.co
SUPABASE_SERVICE_ROLE_KEY=eyJ...
DATABASE_URL=postgresql://postgres:<password>@db.<project>.supabase.co:5432/postgres

AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=us-east-1
S3_BUCKET_NAME=cc-rag-documents

ENVIRONMENT=development
LOG_LEVEL=INFO
ADMIN_KEY=<your-secret>
```

---

## 2. Database Setup

Enable the `vector` extension in your Supabase project:
> Supabase Dashboard → Database → Extensions → search "vector" → Enable

Apply the schema:

```bash
python scripts/run_migrations.py
```

Expected output:
```
Connecting to database...
Applying schema from .../src/db/schema.sql...
Migration complete.
```

---

## 3. S3 — Upload PDFs

Card PDFs must be placed in S3 with this structure:

```
cc-rag-documents/
├── amex/
│   ├── gold.pdf
│   ├── platinum.pdf
│   ├── blue_cash_preferred.pdf
│   ├── blue_cash_everyday.pdf
│   └── hilton_honors.pdf
├── chase/
│   ├── sapphire_preferred.pdf
│   ├── sapphire_reserve.pdf
│   ├── freedom_unlimited.pdf
│   ├── freedom_flex.pdf
│   └── ink_business_preferred.pdf
├── citi/
│   ├── strata_premier.pdf
│   ├── double_cash.pdf
│   ├── custom_cash.pdf
│   ├── diamond_preferred.pdf
│   └── aadvantage_platinum_select.pdf
├── bank_of_america/
│   ├── premium_rewards.pdf
│   ├── customized_cash_rewards.pdf
│   └── travel_rewards.pdf
└── wells_fargo/
    ├── active_cash.pdf
    ├── autograph.pdf
    ├── reflect.pdf
    └── bilt_mastercard.pdf
```

---

## 4. Ingest Documents

**Step 4a — Chunk PDFs:**

```bash
python scripts/run_chunking.py --output data/chunks.jsonl
```

This reads each card from `data/manifest.json`, downloads from S3, extracts and chunks text, and writes `data/chunks.jsonl`.

**Step 4b — Embed and store:**

```bash
python scripts/run_embedding.py --input data/chunks.jsonl
```

This embeds each chunk with OpenAI `text-embedding-3-small` (batches of 100) and upserts into Supabase.

**Step 4c — Create vector index (run once in Supabase SQL editor):**

```sql
CREATE INDEX chunks_embedding_idx ON chunks
    USING ivfflat (embedding vector_cosine_ops) WITH (lists = 45);
```

---

## 5. Run the Backend

```bash
uvicorn src.api.main:app --reload --port 8000
```

On startup the app:
1. Opens a PostgreSQL connection pool
2. Loads all chunks from Supabase and builds the BM25 index in memory

API endpoints:
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/query/stream` | SSE streaming query |
| GET | `/api/v1/cards` | List all cards |
| GET | `/api/v1/cards/{card_id}` | Single card metadata |
| GET | `/api/v1/health` | Health check |
| GET | `/api/v1/metrics` | Prometheus metrics |

Quick test:
```bash
curl -X POST http://localhost:8000/api/v1/query/stream \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the annual fee for Amex Gold?"}' \
  --no-buffer
```

---

## 6. Run the Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

The frontend connects to the backend at `http://localhost:8000` (configured in `frontend/lib/api.ts`).

---

## 7. Run Evaluation

With the backend running:

```bash
python evaluation/run_eval.py
```

Runs 25 golden questions and prints a metrics table. Results are saved to:
- `evaluation/results/metrics.json`
- `evaluation/results/report.md`

Custom dataset or API:
```bash
python evaluation/run_eval.py --dataset evaluation/golden_dataset.json --api http://localhost:8000
```

---

## Code Quality

```bash
# Python linting
ruff check .

# Python formatting
black --check .
black .                  # apply

# Frontend linting
cd frontend && npm run lint

# Frontend formatting
cd frontend && npm run format:check
cd frontend && npm run format    # apply
```

---

## Project Structure

```
rag_coding_exercise/
├── src/
│   ├── api/            # FastAPI app, routes, middleware
│   ├── config/         # Pydantic settings
│   ├── db/             # asyncpg client, schema.sql
│   ├── generation/     # Prompt builder, LLM generator, citation processor
│   ├── ingestion/      # S3 reader, text chunker
│   ├── models/         # Pydantic schemas
│   ├── pipeline/       # RAG orchestration (rag_pipeline.py)
│   ├── retrieval/      # Entity extractor, BM25, hybrid retriever, reranker, gate
│   └── services/       # Embedding service, vector store
├── scripts/            # run_migrations, run_chunking, run_embedding
├── data/               # manifest.json, chunks.jsonl (generated)
├── evaluation/         # golden_dataset.json, run_eval.py
├── frontend/           # Next.js app
├── pyproject.toml      # ruff + black config
└── requirements.txt
```
