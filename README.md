# UniVoice Campus

An accessible, voice-first document assistant for **Hawassa University**, built as a hackathon prototype. Students ask questions in Amharic or English and hear answers grounded in university documents; administrators upload and manage the PDFs the assistant can answer from.


**Live Demo:** https://1-group-usfh.vercel.app

**Pitch Deck:** https://docs.google.com/presentation/d/1Rm8RbW0AmNdBERI3Qm8Amm6g-3YKGyWav7HfPsHVYQo/edit?slide=id.p1#slide=id.p1

**Demo Video:** https://drive.google.com/file/d/1KziIaHOE-DvilmiKGYu48PTcRt0llf7a/view?usp=sharing

**SRS:** https://drive.google.com/file/d/17rrIsBRW3QRNS_Hqi8EMnGekbZB7MVAD/view?usp=sharing

## What it does

- **Student assistant** (`/` and `/assistant`) — a large microphone button, Amharic/English switch, spoken answers, repeat/stop controls, conversation history, and a typed-question fallback. Answers cite the source document and PDF page.
- **Admin dashboard** (`/admin`) — password-protected login, PDF upload by document type (Exams, Calendar, Guidelines, Announcement), indexing status, embedded-passage inspection, and deletion.
- **Grounded RAG** — answers come only from retrieved document chunks. If nothing relevant is found, the assistant says so instead of guessing.

## Architecture

```text
Admin browser ──┐
                ├── React (Vite) ── FastAPI ── Supabase (Postgres + pgvector, Storage)
Student browser ┘                     │
                                      ├── Addis AI (STT, chat, translation, TTS fallback)
                                      ├── Google Gemini (embeddings, chat fallback)
                                      └── Edge neural TTS (primary speech output)
```

Upload flow:

```text
PDF → FastAPI → PyMuPDF extract → chunk → Gemini embeddings → Supabase Storage + pgvector
```

Question flow:

```text
text/voice → (Addis AI STT) → embed query → pgvector similarity search
          → Addis AI chat (Gemini fallback) → answer + sources → TTS
```

## Tech stack

| Layer            | Technology                                                        |
| ---------------- | ----------------------------------------------------------------- |
| Frontend         | React 18, React Router, Vite 6                                    |
| Backend          | Python 3.12, FastAPI, Uvicorn                                     |
| PDF extraction   | PyMuPDF                                                           |
| Chunking         | Python sliding window (default 800 chars, 150 overlap)            |
| Embeddings       | Google Gemini `gemini-embedding-001` (384-dim, normalized)        |
| Vector storage   | Supabase PostgreSQL + pgvector (HNSW, cosine distance)            |
| File storage     | Supabase Storage (private `documents` bucket)                     |
| Speech-to-text   | Addis AI                                                          |
| Answer generation| Addis AI chat, with Gemini as fallback                            |
| Text-to-speech   | Edge neural TTS (primary), Addis AI TTS (fallback)                |
| Auth             | Admin password + JWT (HS256)                                      |

Embeddings are generated through the Gemini API rather than a local model, so the backend stays within a 512 MB deployment budget.

## Project structure

```text
.
├── backend/
│   ├── main.py                 # FastAPI app, CORS, router mounting, /health
│   ├── config.py               # Environment-driven settings
│   ├── routes/
│   │   ├── admin.py            # Admin login + JWT dependency
│   │   ├── documents.py        # Upload, list, inspect, delete PDFs
│   │   └── assistant.py        # Ask, voice, indexed documents, welcome
│   ├── rag/
│   │   ├── extract.py          # PyMuPDF page extraction
│   │   ├── chunk.py            # Overlapping page-aware chunking
│   │   ├── embeddings.py       # Gemini embedding API (passages + queries)
│   │   └── retrieval.py        # Query building + vector search
│   └── services/
│       ├── addis_ai.py         # STT, chat, translation, TTS
│       └── supabase.py         # Documents, chunks, storage, match_chunks RPC
├── frontend/
│   ├── src/admin/AdminPage.jsx
│   ├── src/student/VoiceAssistant.jsx
│   ├── src/student/Conversation.jsx
│   ├── src/api.js
│   └── src/documentTypes.js
├── supabase/
│   ├── setup.sql               # One-shot schema, RPC, grants, bucket
│   ├── storage.sql             # Private documents bucket
│   └── migrations/             # 001 schema, 002 match_chunks with type
├── tests/test_chunk.py
└── .env.example                # Points to backend/.env and frontend/.env
```

## Getting started

### Prerequisites

- Python 3.12+
- Node.js 20+ and npm
- `ffmpeg` on `PATH` (converts browser recordings to WAV for speech-to-text)
- A Supabase project
- Addis AI API key and a Google Gemini API key

### 1. Set up Supabase

Run `supabase/setup.sql` in the Supabase SQL editor. It creates the `documents` and `chunks` tables, the pgvector index, the `match_chunks` RPC, grants, and the private `documents` storage bucket.

> The schema expects **384-dimensional** embeddings. If you change `EMBEDDING_DIM`, update `vector(384)` in the SQL and the RPC signature as well.

### 2. Run the backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then fill in the values
uvicorn main:app --reload --port 8000
```

Health check: <http://127.0.0.1:8000/health> → `{"ok": true}`

### 3. Run the frontend

```bash
cd frontend
npm install
cp .env.example .env        # VITE_API_BASE_URL=http://localhost:8000
npm run dev
```

Open <http://localhost:5173>. The Vite dev server also proxies API routes to `127.0.0.1:8000`.

## Environment variables

Backend values live in `backend/.env` (see `backend/.env.example`).

| Variable | Purpose |
| -------- | ------- |
| `ADDIS_API_KEY` | Addis AI key for STT, chat, translation, TTS |
| `ADDIS_VOICE_ID_AM` | Addis Amharic voice ID (default `am-hamen`) |
| `GEMINI_API_KEY` | Gemini key for embeddings and chat fallback |
| `GEMINI_MODEL` | Chat fallback model (default `gemini-flash-lite-latest`) |
| `GEMINI_EMBEDDING_MODEL` | Embedding model (default `gemini-embedding-001`) |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Service-role key — backend only, never the frontend |
| `SUPABASE_BUCKET` | Storage bucket (default `documents`) |
| `ADMIN_USERNAME` | Admin dashboard username (default `admin`) |
| `ADMIN_PASSWORD` | Admin dashboard password |
| `JWT_SECRET` | Secret used to sign admin tokens |
| `JWT_EXPIRE_MINUTES` | Admin token lifetime (default 240) |
| `EMBEDDING_DIM` | Embedding dimensions (default 384; must match SQL) |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | Chunking window (default 800 / 150) |
| `TOP_K` | Retrieved chunks per question (default 5) |
| `MATCH_THRESHOLD` | Maximum cosine distance accepted (default 0.80) |
| `HISTORY_TURNS` | Conversation turns sent to the model (default 4) |
| `CORS_ORIGINS` | Comma-separated allowed origins (default `http://localhost:5173`) |
| `MAX_UPLOAD_MB` | PDF size limit (default 15) |

Frontend values live in `frontend/.env`:

| Variable | Purpose |
| -------- | ------- |
| `VITE_API_BASE_URL` | Backend base URL (e.g. `http://localhost:8000`) |

## API

| Method | Path | Description |
| ------ | ---- | ----------- |
| `GET` | `/` , `/health` | Health check |
| `POST` | `/admin/login` | Exchange admin username and password for a JWT |
| `GET` | `/admin/documents` | List all documents and statuses (auth) |
| `POST` | `/admin/documents` | Upload and index a PDF (`file`, `type`) (auth) |
| `GET` | `/admin/documents/{id}/chunks` | List stored passages (auth) |
| `DELETE` | `/admin/documents/{id}` | Delete document, chunks, and stored file (auth) |
| `POST` | `/assistant/ask` | Answer a typed question (`question`, `lang`, `history`) |
| `POST` | `/assistant/voice` | Transcribe audio, answer, and return speech |
| `GET` | `/assistant/documents` | List indexed documents |
| `GET` | `/assistant/welcome` | Welcome text and optional audio (`lang`) |

Admin routes require `Authorization: Bearer <token>`.

## How answers stay grounded

1. The PDF is extracted page by page and split into overlapping chunks that keep page numbers.
2. Each chunk is embedded with Gemini (`RETRIEVAL_DOCUMENT`) and stored with its vector.
3. A question is embedded with `RETRIEVAL_QUERY`; the previous student turn is prepended to preserve context in follow-ups.
4. `match_chunks` returns the nearest indexed chunks; results above `MATCH_THRESHOLD` are discarded.
5. The chat model receives only those chunks and must reply `NOT_FOUND` if the answer is absent.
6. The UI shows the answer plus the document name and page it came from.

Amharic answers are synthesized with Edge neural TTS (`am-ET-MekdesNeural`), falling back to Addis AI TTS. English answers are spoken by the browser's speech synthesis.

## Testing

The chunking tests use pytest:

```bash
pip install pytest
pytest tests
```

## Notes and limitations

- This is a demo-level prototype: one shared admin username/password and no student accounts.
- Only text-based PDFs are supported; scanned/image-only PDFs produce no chunks.
- The document types are fixed to Exams, Calendar, Guidelines, and Announcement.
- Supabase keys stay on the backend; the frontend never talks to Supabase directly.
- English speech output depends on the browser's available voices.


## Credits and open-source acknowledgements

| Tool / Model | Used for |
| --- | --- |
| [FastAPI](https://fastapi.tiangolo.com/) | Backend REST API framework |
| [React 18](https://react.dev/) + [Vite](https://vitejs.dev/) | Frontend UI framework |
| [PyMuPDF](https://pymupdf.readthedocs.io/) | PDF text extraction |
| [Supabase](https://supabase.com/) + [pgvector](https://github.com/pgvector/pgvector) | Vector database and file storage |
| [Google Gemini API](https://ai.google.dev/) | Embeddings (`gemini-embedding-001`) and chat fallback |
| [Addis AI](https://addisai.et/) | Amharic speech-to-text, chat, and TTS |
| [Edge TTS](https://github.com/rany2/edge-tts) (`am-ET-MekdesNeural`) | Primary Amharic neural text-to-speech |


## License

See [LICENSE](LICENSE).
