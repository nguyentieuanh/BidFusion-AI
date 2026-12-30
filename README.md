# BidFusion AI

**Nền tảng quản lý đấu thầu thông minh** — Phân tích HSMT, đối chiếu năng lực, tối ưu chiến lược đấu thầu với AI.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14, TypeScript, Tailwind CSS, shadcn/ui, Zustand, TanStack Query |
| Backend | FastAPI (Python 3.12), SQLAlchemy 2.x async, Pydantic v2 |
| Database | PostgreSQL 16 (32 tables) |
| Vector DB | Qdrant (semantic search, RAG) |
| Cache | Redis 7 |
| File Storage | MinIO (S3-compatible) |
| AI/LLM | Gemini 3.5 Flash (LLM), Azure text-embedding-3-large (embeddings) |
| OCR | VNPT SmartReader (scanned PDFs), PyMuPDF (text-based PDFs) |
| PDF Processing | PyMuPDF + pdfplumber |

## Architecture

```
┌──────────────┐     ┌──────────────────────────────────────┐
│   Frontend   │────▶│          Backend (FastAPI)            │
│  (Next.js)   │     │                                      │
│  Port 3000   │     │  API Layer → Services → DAL → DB     │
└──────────────┘     │                                      │
                     │  AI Pipeline:                        │
                     │  PDF → Markdown → TOC → Requirements │
                     │  → RAG (Qdrant) → Evidence Matching  │
                     │  → Win Probability                   │
                     └──────────┬───────────────────────────┘
                                │
         ┌──────────┬───────────┼───────────┬────────┐
         ▼          ▼           ▼           ▼        ▼
    PostgreSQL   Qdrant      Redis      MinIO    Gemini/Azure
     Port 5432  Port 6333   Port 6379  Port 9000   (Cloud)
```

## Prerequisites

- Python 3.12+
- Node.js 18+
- Docker & Docker Compose
- PostgreSQL 16+ (local or Docker)
- uv (Python package manager): `brew install uv` or `pip install uv`

## Quick Start

### 1. Clone & configure

```bash
git clone <repo-url>
cd MVP_MoiThau
cp .env.example .env
```

Edit `.env` and fill in:
```
POSTGRES_PASSWORD=your_password
DATABASE_URL=postgresql+asyncpg://bidfusion:your_password@localhost:5432/bidfusion
DATABASE_URL_SYNC=postgresql://bidfusion:your_password@localhost:5432/bidfusion
JWT_SECRET_KEY=generate_random_64_char_string
MINIO_ROOT_PASSWORD=your_minio_password
API_KEY=your_gemini_api_key
AZURE_DI_ENDPOINT=your_azure_endpoint
AZURE_DI_KEY=your_azure_key
```

### 2. Start infrastructure

```bash
# Start Qdrant, Redis, MinIO
docker compose up -d

# Verify
curl http://localhost:6333/collections  # Qdrant
docker exec bidfusion-redis redis-cli ping  # Redis
curl http://localhost:9000/minio/health/live  # MinIO
```

### 3. Setup PostgreSQL

If using local PostgreSQL:
```bash
psql -U postgres -c "CREATE USER bidfusion WITH PASSWORD 'your_password';"
psql -U postgres -c "CREATE DATABASE bidfusion OWNER bidfusion;"
psql -U postgres -c "CREATE DATABASE bidfusion_test OWNER bidfusion;"
```

### 4. Backend setup

```bash
cd backend
uv sync                          # Install dependencies
uv run alembic upgrade head      # Run migrations (creates 32 tables)
uv run python -m app.scripts.seed_admin      # Create admin user
uv run python -m app.scripts.seed_demo       # Seed demo data (VNPT-IT + 5 tenders)
uv run python -m app.scripts.seed_ai_tasks   # Seed AI task configs
uv run python -m app.scripts.seed_pdfs       # Upload demo PDFs to MinIO
```

### 5. Frontend setup

```bash
cd frontend
npm install
echo "NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1" > .env.local
npm run build  # Verify build passes
```

### 6. Run

```bash
# Terminal 1: Backend
cd backend
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Frontend
cd frontend
npm run dev
```

Open http://localhost:3000

### 7. Default accounts

After seeding, these accounts are available:
- Admin: seed script creates one (check seed_admin.py for credentials)
- Demo user: linked to VNPT-IT company profile

## Project Structure

```
MVP_MoiThau/
├── .env.example              # Environment template
├── docker-compose.yml        # Qdrant + Redis + MinIO
│
├── backend/                  # FastAPI application
│   ├── pyproject.toml
│   ├── alembic/              # DB migrations
│   ├── app/
│   │   ├── main.py           # FastAPI entry point
│   │   ├── config.py         # Settings from .env
│   │   ├── dependencies.py   # DI (auth, DB session)
│   │   ├── core/             # Security, storage, cache, exceptions, normalize
│   │   ├── models/           # SQLAlchemy models (32 tables)
│   │   ├── schemas/          # Pydantic request/response
│   │   ├── dal/              # Data Access Layer (DB operations)
│   │   ├── services/         # Business logic
│   │   ├── api/v1/           # API endpoints
│   │   │   ├── auth.py       # Register, login, JWT
│   │   │   ├── users.py      # Admin user management
│   │   │   ├── tenders.py    # Tender CRUD + PDF upload/serve
│   │   │   ├── companies.py  # Company + capabilities CRUD
│   │   │   ├── ai_tasks.py   # AI task config CRUD
│   │   │   ├── analyze.py    # AI pipeline trigger + results
│   │   │   └── agents.py     # LangGraph agent invoke
│   │   ├── agents/           # AI Pipeline
│   │   │   ├── shared/
│   │   │   │   ├── pdf_pipeline.py       # PDF → Markdown (PyMuPDF + VNPT OCR)
│   │   │   │   ├── toc_extractor.py      # TOC extraction from first 10 pages
│   │   │   │   ├── requirement_extractor.py  # Requirement extraction (full text, source tracing)
│   │   │   │   ├── capability_indexer.py # Embed capabilities → Qdrant
│   │   │   │   ├── rag_indexer.py        # Semantic chunking + Qdrant indexing
│   │   │   │   ├── evidence_matcher.py   # RAG retrieve + LLM evaluate
│   │   │   │   ├── llm_client.py         # Gemini LLM wrapper
│   │   │   │   ├── vnpt_ocr.py           # VNPT SmartReader OCR client
│   │   │   │   └── cost_tracker.py       # API call cost/token tracking
│   │   │   ├── understanding/    # Stage 1 LangGraph agent
│   │   │   ├── evidence_matching/ # Stage 2
│   │   │   ├── portfolio/        # Stage 3
│   │   │   └── document/         # Stage 4
│   │   └── scripts/          # Seed scripts
│   ├── data_demo/            # Demo data
│   │   ├── tenders/          # 5 tender JSONs + PDFs
│   │   ├── company/          # VNPT-IT capability JSONs
│   │   └── matching_analysis.json
│   └── tests/                # pytest (18 tests)
│
├── frontend/                 # Next.js application
│   ├── package.json
│   ├── src/
│   │   ├── app/
│   │   │   ├── (auth)/       # Login, Register pages
│   │   │   ├── (dashboard)/  # Main app pages
│   │   │   │   ├── dashboard/    # Overview + KPIs
│   │   │   │   ├── tenders/      # Tender list + detail (PDF + AI analysis)
│   │   │   │   ├── company/      # Company capabilities (6 tabs)
│   │   │   │   ├── portfolio/    # Strategy
│   │   │   │   ├── documents/    # Document workspace
│   │   │   │   ├── results/      # Bid results
│   │   │   │   ├── admin/users/  # User management
│   │   │   │   └── settings/     # 15 config sub-pages
│   │   │   └── layout.tsx
│   │   ├── components/       # shadcn/ui components
│   │   ├── hooks/            # useAuth
│   │   ├── stores/           # Zustand auth store
│   │   └── lib/              # API client, normalize utils
│   └── public/
│
└── demo/                     # Product spec docs
```

## AI Pipeline

When user clicks "Chạy AI phân tích" on a tender:

```
1. PDF → Markdown      (PyMuPDF local, ~2s for 130 pages)
2. TOC Extraction       (LLM reads 10 pages, identifies sections + priorities)
3. Requirement Extract  (LLM reads full HSMT, extracts requirements with source page tracing)
4. Capability Indexing  (Embed company capabilities → Qdrant, runs ONCE per company)
5. Evidence Matching    (For each requirement: query Qdrant → retrieve evidence → LLM evaluate)
6. Win Probability      (LLM estimates based on matching results)
```

**Cost per tender analysis:** ~$0.006 (40 API calls, 300K tokens, ~120s)

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/v1/auth/register | Register (status=waiting) |
| POST | /api/v1/auth/login | Login → JWT token |
| GET | /api/v1/auth/me | Current user profile |
| GET/POST | /api/v1/tenders | List/create tenders |
| GET | /api/v1/tenders/{id} | Tender detail |
| POST | /api/v1/tenders/{id}/upload | Upload HSMT PDF |
| GET | /api/v1/tenders/{id}/pdf | Serve PDF (token auth) |
| POST | /api/v1/tenders/{id}/analyze | Trigger AI analysis |
| GET | /api/v1/tenders/{id}/analysis | Get AI results |
| GET | /api/v1/companies/{id}/capabilities | Company capabilities (6 groups) |
| GET/POST/PUT/DELETE | /api/v1/ai-tasks | AI task config CRUD |
| GET/POST | /api/v1/users | User management (admin) |

Full OpenAPI docs: http://localhost:8000/docs

## Database Schema (32 tables)

**Core:** users, companies, tenders, tender_documents
**Capabilities:** contracts, personnel, financials, certifications, equipment, partners
**AI:** extracted_requirements, evidence_matches, portfolio_selections, what_if_scenarios
**Documents:** bid_documents, document_versions, qa_issues
**Approvals:** approval_gates, approval_decisions
**Config:** categories, data_sources, workflows, required_documents, notification_configs, labor_resources, unit_prices, ai_tasks, roles
**Results:** tender_results, tender_costs, audit_logs

## Tests

```bash
cd backend
uv run pytest tests/ -v  # 18 tests (DB, DAL, API auth)
```

## Demo Data

After running seed scripts:
- **Company:** VNPT Technology (6 contracts, 10 personnel, 3yr financials, 8 certs, 5 partners)
- **Tenders:** 5 IT procurement packages (18.5B-45B VND)
- **PDFs:** Real HSMT documents from gov.vn (vista.gov.vn, mof.gov.vn, mae.gov.vn)
- **AI Tasks:** 5 configurable prompts (scan, extract, match, analyze, explain)

## Environment Variables

See `.env.example` for full list. Required:
- `DATABASE_URL` — PostgreSQL connection
- `API_KEY` — Gemini API key (for LLM calls)
- `AZURE_DI_ENDPOINT` + `AZURE_DI_KEY` — Azure embedding API
- `JWT_SECRET_KEY` — JWT signing key

Optional:
- `VNPT_API_KEY` — VNPT SmartReader OCR (for scanned PDFs)
- `SMARTBOT_BOT_ID` — VNPT SmartBot (alternative LLM)

## Deploy (Docker production)

```bash
# Build
docker build -t bidfusion-backend ./backend
docker build -t bidfusion-frontend ./frontend

# Or use docker-compose with all services
docker compose -f docker-compose.prod.yml up -d
```

## License

Private — VNPT AI Hackathon 2026
