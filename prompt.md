Perfect. Let's keep the architecture simple. No complicated infrastructure and no unnecessary services.

We'll use Python scripts for the RAG pipeline, FastAPI for the backend, and Supabase only where persistent storage is needed.

### 1\. Final technology stack

| Component      | Technology                 |
| -------------- | -------------------------- |
| Frontend       | Simple React interface     |
| Backend        | Python + FastAPI           |
| AI / STT / TTS | Addis AI API               |
| PDF extraction | PyMuPDF                    |
| Chunking       | Python                     |
| Embeddings     | Ready-made embedding model |
| Vector storage | Supabase with pgvector     |
| File storage   | Supabase Storage           |

We should first verify whether Addis AI provides an embedding endpoint. If not, use a separate embedding model.

### 2\. Simple architecture

Admin uploads university documents

FastAPI backend

Receives and processes documents

Python RAG scripts

Extract → Chunk → Embed

Supabase

Store files, chunks, embeddings and metadata

Student asks a question

Voice → Addis AI STT → Python retrieval

Supabase vector search

Find relevant document chunks

Addis AI LLM → Addis AI TTS

Generate and speak the answer

### 3\. Python backend organization

Keep the code organized into a few files:

backend/
│
├── main.py
├── config.py
│
├── routes/
│   ├── documents.py
│   └── assistant.py
│
├── rag/
│   ├── extract.py
│   ├── chunk.py
│   ├── embeddings.py
│   └── retrieval.py
│
├── services/
│   ├── addis_ai.py
│   └── supabase.py
│
└── requirements.txt
### What each file does

* extract.py: Extract text from uploaded PDFs.

* chunk.py: Split text into meaningful sections.

* embeddings.py: Generate vectors.

* retrieval.py: Find relevant sections for questions.

* addis_ai.py: Handle STT, LLM and TTS API calls.

* documents.py: Handle administrator uploads.

* assistant.py: Handle student questions.

### 4\. Two-hour development priority

| Time        | What to complete                                    |
| ----------- | --------------------------------------------------- |
| 0–15 min    | Backend setup, Addis AI key and Supabase connection |
| 15–40 min   | PDF extraction, chunking and embeddings             |
| 40–60 min   | Supabase storage and retrieval                      |
| 60–80 min   | Addis AI question answering                         |
| 80–100 min  | STT and TTS integration                             |
| 100–120 min | Frontend connection and demonstration               |

Build text-based RAG first. If the student can type a question and receive the correct answer, then add voice input and output.

### 5\. One architectural decision I recommend

Keep all Supabase operations behind your FastAPI backend.

The frontend should never directly access your Supabase service-role key or Addis AI secret key.

This gives you one place to manage document permissions, retrieval, and AI requests.

For the two-hour prototype, I'd also avoid student accounts and personal records. Use shared university documents and a single demo student.

The result is a simple, understandable system that the team can actually finish and demonstrate.
for database use supabase
