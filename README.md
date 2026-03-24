# 🧠 RAG Chatbot — Production-Ready AI Assistant

A full-stack chatbot with **Retrieval-Augmented Generation (RAG)**, **persistent memory**, and **streaming responses**, built with FastAPI, React, MongoDB, and Pinecone.

---

## 🏗 System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      FRONTEND (React)                        │
│  Auth → Session Sidebar → Chat Window → Message Bubbles      │
│  Zustand state · SSE streaming · Markdown rendering          │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTP / SSE (REST API)
┌──────────────────────▼──────────────────────────────────────┐
│                   API LAYER (FastAPI)                        │
│  /auth  /chat  /history  /memory  /documents  /admin         │
│  JWT Middleware · Rate Limiting · Background Tasks           │
└──────────┬───────────────────────┬──────────────────────────┘
           │                       │
┌──────────▼──────────┐  ┌─────────▼──────────────────────────┐
│    RAG PIPELINE      │  │         MEMORY LAYER               │
│                      │  │                                    │
│  1. Embed query      │  │  Short-term:  last N messages      │
│  2. Vector search    │  │  Long-term:   MongoDB facts/goals  │
│  3. Inject context   │  │  Semantic:    Pinecone embeddings  │
│  4. LLM generation   │  │                                    │
└──────────┬──────────┘  └─────────┬──────────────────────────┘
           │                       │
┌──────────▼───────────────────────▼──────────────────────────┐
│                     STORAGE LAYER                            │
│  MongoDB (users, sessions, messages, memories, documents)    │
│  Pinecone (document chunks · semantic memories)              │
│  Redis (optional query caching)                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
rag-chatbot/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app & lifespan
│   │   ├── config.py                # Pydantic settings (env vars)
│   │   ├── models/
│   │   │   ├── user.py              # User & session schemas
│   │   │   ├── chat.py              # Message models
│   │   │   └── memory.py            # Memory models
│   │   ├── routers/
│   │   │   ├── auth.py              # Register, login, JWT
│   │   │   ├── chat.py              # Streaming chat + sessions
│   │   │   ├── history.py           # Fetch session history
│   │   │   ├── memory.py            # CRUD memory endpoints
│   │   │   ├── documents.py         # Upload / index documents
│   │   │   └── admin.py             # Dashboard stats
│   │   ├── services/
│   │   │   ├── embedding_service.py # OpenAI embeddings + cache
│   │   │   ├── pinecone_service.py  # Vector DB operations
│   │   │   ├── memory_service.py    # 3-tier memory management
│   │   │   └── rag_service.py       # Full RAG pipeline
│   │   └── database/
│   │       └── mongo.py             # Motor async connection
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.jsx                  # Root — auth gate + layout
│   │   ├── main.jsx                 # React entry point
│   │   ├── index.css                # Tailwind + custom styles
│   │   ├── api/client.js            # All API calls + SSE streaming
│   │   ├── store/chatStore.js       # Zustand global state
│   │   └── components/
│   │       ├── Auth/AuthPage.jsx    # Login + Register
│   │       ├── Sidebar/Sidebar.jsx  # Sessions, docs, memory panels
│   │       └── Chat/
│   │           ├── ChatWindow.jsx   # Message list + empty state
│   │           ├── MessageBubble.jsx # Markdown + sources + feedback
│   │           ├── TypingIndicator.jsx # Animated dots + streaming
│   │           └── InputBar.jsx     # Auto-resize textarea
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── nginx.conf
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- OpenAI API key (GPT-4o access)
- Pinecone account (free tier works)

### Step 1 — Clone & configure
```bash
git clone <your-repo>
cd rag-chatbot
cp .env.example .env
```

Edit `.env` with your API keys:
```env
OPENAI_API_KEY=sk-...
PINECONE_API_KEY=...
JWT_SECRET=<run: openssl rand -hex 32>
```

### Step 2 — Run with Docker Compose
```bash
docker-compose up --build
```

### Step 3 — Access the app
| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Docs (Swagger) | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |

---

## 🛠 Local Development (without Docker)

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env        # configure your keys

uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
# Create .env.local:
echo "VITE_API_URL=http://localhost:8000" > .env.local
npm run dev
```

---

## 📡 API Reference

### Authentication

| Method | Endpoint | Body | Description |
|--------|----------|------|-------------|
| POST | `/auth/register` | `{username, email, password}` | Create account |
| POST | `/auth/login` | `{email, password}` | Login → JWT |
| GET | `/auth/me` | — | Current user profile |

### Chat (requires `Authorization: Bearer <token>`)

| Method | Endpoint | Body / Query | Description |
|--------|----------|--------------|-------------|
| POST | `/chat` | `{message, session_id?}` | Send message (streaming SSE) |
| GET | `/chat/sessions` | — | List user's sessions |
| POST | `/chat/sessions` | `{title?}` | Create session |
| DELETE | `/chat/sessions/{id}` | — | Delete session |
| POST | `/chat/feedback` | `{message_id, feedback}` | Thumbs up/down |

### History

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/history/{session_id}` | All messages in a session |

### Memory

| Method | Endpoint | Body / Query | Description |
|--------|----------|--------------|-------------|
| POST | `/memory/store` | `{content, memory_type, importance}` | Store memory |
| GET | `/memory/retrieve` | `?query=&top_k=` | Semantic search |
| GET | `/memory/list` | `?limit=` | List all memories |
| DELETE | `/memory/{id}` | — | Delete memory |

### Documents

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/documents/upload` | Upload .txt/.md → chunk → embed |
| GET | `/documents/list` | List uploaded docs |
| DELETE | `/documents/{id}` | Delete doc + Pinecone vectors |

### Admin (admin role required)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/stats` | Message counts, feedback rates |
| GET | `/admin/users` | List all users |

---

## 🧠 RAG Pipeline Detail

```
User Message
     │
     ▼
[Embedding Service] ──► text-embedding-3-large
     │
     ▼
[Pinecone Search] ──► top-5 document chunks (namespace: documents)
     │
[Pinecone Search] ──► top-3 semantic memories (namespace: memory)
     │
[MongoDB] ──────────► last 20 conversation messages (short-term)
     │
     ▼
[Prompt Builder]
  ├── System prompt (identity + instructions)
  ├── Retrieved document context (with sources)
  ├── Relevant past memories
  └── Recent conversation history
     │
     ▼
[GPT-4o] streaming
     │
     ▼
  Response tokens → SSE stream → Frontend
     │
  Background tasks:
  ├── Save assistant message to MongoDB
  ├── Auto-extract memories (GPT-4o-mini)
  └── Summarize session if > 20 messages
```

---

## 🗄 Database Schema

### MongoDB Collections

**users**
```json
{
  "_id": "uuid",
  "username": "johndoe",
  "email": "john@example.com",
  "hashed_password": "bcrypt-hash",
  "created_at": "ISODate",
  "is_active": true,
  "role": "user"
}
```

**sessions**
```json
{
  "_id": "uuid",
  "user_id": "uuid",
  "title": "First 50 chars of first message",
  "created_at": "ISODate",
  "updated_at": "ISODate",
  "message_count": 14,
  "summary": "LLM-generated session summary"
}
```

**messages**
```json
{
  "_id": "uuid",
  "session_id": "uuid",
  "user_id": "uuid",
  "role": "user | assistant",
  "content": "message text",
  "created_at": "ISODate",
  "sources": [{"source": "file.txt", "score": 0.92, "text": "..."}],
  "feedback": "up | down | null",
  "tokens_used": 312
}
```

**memories**
```json
{
  "_id": "uuid",
  "user_id": "uuid",
  "content": "User prefers Python over JavaScript",
  "memory_type": "fact | goal | interaction | summary",
  "importance": 0.8,
  "embedding_id": "uuid",
  "created_at": "ISODate",
  "last_accessed": "ISODate",
  "access_count": 3
}
```

**documents**
```json
{
  "_id": "uuid",
  "user_id": "uuid",
  "filename": "company-handbook.txt",
  "chunk_count": 42,
  "vector_ids": ["uuid_chunk_0", "uuid_chunk_1", "..."],
  "uploaded_at": "ISODate",
  "char_count": 18500
}
```

### Pinecone Namespaces

| Namespace | Contents | Filter |
|-----------|----------|--------|
| `documents` | Document chunks (text, source, doc_id) | `user_id` |
| `memory` | User memory embeddings (content, type) | `user_id` |

---

## ⚙️ Configuration Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | required | OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o` | Chat completion model |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-large` | Embedding model |
| `PINECONE_API_KEY` | required | Pinecone API key |
| `PINECONE_INDEX_NAME` | `rag-chatbot` | Index name |
| `MONGODB_URI` | `mongodb://mongo:27017/ragchatbot` | MongoDB URI |
| `JWT_SECRET` | required | Min 32 chars random secret |
| `JWT_EXPIRE_MINUTES` | `1440` | Token expiry (24h) |
| `TOP_K_RESULTS` | `5` | Vector search top-k |
| `SHORT_TERM_MEMORY_SIZE` | `20` | Messages in context |
| `CHUNK_SIZE` | `500` | Doc chunk size (tokens) |
| `CHUNK_OVERLAP` | `50` | Chunk overlap (tokens) |

---

## 🔐 Security

- Passwords hashed with **bcrypt** (cost factor 12)
- **JWT** tokens with expiry — never stored in localStorage (use httpOnly cookies in production)
- **User isolation** — all MongoDB and Pinecone queries filtered by `user_id`
- API keys only in environment variables, never in code
- Rate limiting via **slowapi** on chat endpoints
- CORS restricted to configured origins
- Admin endpoints require `role: admin` in JWT

---

## 📈 Performance & Scaling

| Concern | Solution |
|---------|----------|
| Embedding cost | In-memory cache (SHA-256 keyed) |
| Large documents | Token-aware chunking with overlap |
| Context overflow | Token counting + truncation before LLM call |
| Long sessions | Auto-summarization every 20 messages |
| Response latency | Streaming SSE (first token < 1s) |
| Memory retrieval | Pinecone ANN search (sub-100ms at scale) |
| Batch embedding | Single API call for multi-chunk documents |

---

## 🌍 Bonus Features (Extension Points)

| Feature | How to Add |
|---------|------------|
| Voice input | Web Speech API in `InputBar.jsx` |
| Voice output | ElevenLabs API after each response |
| Multilingual | Add language detection; translate before embedding |
| PDF upload | Add `pypdf` to backend; extract text before chunking |
| Face auth | integrate `face-api.js` in AuthPage |
| Analytics dashboard | Add Chart.js to Admin panel; query `/admin/stats` |
| Redis caching | Cache embedding + search results with TTL |
| Webhook alerts | Trigger on low satisfaction score |
