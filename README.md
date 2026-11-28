# UniVoice Campus

A text-first Amharic university-document assistant for a two-hour hackathon prototype.

## Stack

- React: accessible browser interface
- FastAPI: document upload, STT, retrieval, and answer routes
- PyMuPDF: PDF extraction
- Supabase Storage and PostgreSQL/pgvector: files and vector search
- Addis AI: embedding, STT, LLM, and TTS

## Setup

1. Create a Supabase project and run `supabase/migrations/001_initial_schema.sql`.
2. Run `supabase/storage.sql` to create the private document bucket.
3. Copy `.env.example` to `.env` and fill in Supabase and Addis AI values.
4. Create the Python environment and install the backend dependencies.
5. Start FastAPI: `cd backend && uvicorn main:app --reload --port 8000`
6. Start React: `cd frontend && npm install && npm run dev`

## Addis AI configuration

The exact Addis AI API host and endpoint paths must be confirmed. This repository does not guess or encode credentials. Set `ADDIS_AI_BASE_URL` and the four path variables before testing.

Before production use, confirm:

- whether Addis AI provides embeddings;
- embedding vector dimensions;
- whether the documented response shape is text/embedding or OpenAI-style;
- STT, chat, and TTS request formats;
- licence and data-processing terms.

The current pgvector schema expects 1536-dimensional embeddings. Update both the SQL migration and RPC function if the verified model uses another dimension.

## Grounding

Answers are generated only from chunks retrieved from Supabase. If retrieval returns no chunks, the backend refuses. Source document names and PDF page numbers are returned with the answer.
