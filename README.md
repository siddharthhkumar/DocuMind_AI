# 🧠 DocuMind AI

> **Production-ready Intelligent Document Q&A Platform**  
> Powered by Gemini 2.5 Flash · HuggingFace Embeddings · ChromaDB · Next.js 15

![DocuMind AI Banner](./docs/banner.png)

---

## ✨ Features

- 📄 **Multi-format Upload** — PDF, DOCX, TXT support with drag-and-drop
- 🔍 **Semantic Search** — HuggingFace `all-MiniLM-L6-v2` embeddings + ChromaDB
- 🤖 **AI Q&A** — Streaming answers from Gemini 2.5 Flash with source citations
- 🎨 **3D Animated UI** — React Three Fiber neural network scene, holographic cards
- 🚀 **Production-Ready** — Docker Compose, structured logging, CORS, health checks

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────┐
│              Next.js 15 Frontend         │
│  React Three Fiber · shadcn/ui · Tailwind│
└───────────────┬─────────────────────────┘
                │ HTTP / SSE
┌───────────────▼─────────────────────────┐
│            FastAPI Backend               │
│  Document Processor · Embedding Service  │
│  LLM Service · Vector Store              │
└─────┬───────────────────┬───────────────┘
      │                   │
┌─────▼──────┐    ┌───────▼────────┐
│  ChromaDB  │    │ Gemini 2.5     │
│ Vector DB  │    │ Flash (Google) │
└────────────┘    └────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- Node.js 20+

### 1. Clone & Configure

```bash
git clone https://github.com/yourusername/documind-ai.git
cd documind-ai

# Backend env
cp backend/.env.example backend/.env
# Add your GEMINI_API_KEY to backend/.env

# Frontend env
cp frontend/.env.local.example frontend/.env.local
```

### 2. Docker Compose (Recommended)

```bash
docker-compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### 3. Local Development

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

---

## 📡 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/health` | Health check |
| POST | `/api/v1/documents/upload` | Upload document |
| GET | `/api/v1/documents` | List documents |
| GET | `/api/v1/documents/{id}` | Get document |
| DELETE | `/api/v1/documents/{id}` | Delete document |
| POST | `/api/v1/query` | RAG query (streaming) |

Full interactive docs at `/docs` (Swagger UI).

---

## 🗂️ Project Structure

```
DocuMind AI/
├── backend/          # FastAPI application
│   ├── app/
│   │   ├── api/      # Route handlers
│   │   ├── core/     # Security, logging
│   │   ├── models/   # Pydantic schemas
│   │   ├── services/ # Business logic
│   │   └── utils/    # Helpers
│   └── tests/
├── frontend/         # Next.js 15 application
│   └── src/
│       ├── app/      # App Router pages
│       ├── components/
│       │   ├── three/    # 3D React Three Fiber
│       │   ├── layout/
│       │   ├── documents/
│       │   └── query/
│       ├── hooks/
│       ├── lib/
│       └── types/
└── docker-compose.yml
```

---

## 🔧 Environment Variables

### Backend (`backend/.env`)

| Variable | Description | Required |
|----------|-------------|----------|
| `GEMINI_API_KEY` | Google AI Studio API key | ✅ |
| `CHROMA_PERSIST_DIR` | ChromaDB storage path | ✅ |
| `UPLOAD_DIR` | Document upload directory | ✅ |
| `ALLOWED_ORIGINS` | CORS allowed origins | ✅ |
| `MAX_UPLOAD_SIZE_MB` | Max file size in MB | ✅ |

### Frontend (`frontend/.env.local`)

| Variable | Description |
|----------|-------------|
| `NEXT_PUBLIC_API_URL` | Backend base URL |

---

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest tests/ -v --cov=app

# Frontend type check
cd frontend
npx tsc --noEmit
```

---

## 📄 License

MIT © DocuMind AI Team
