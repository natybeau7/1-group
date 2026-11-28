create extension if not exists vector;

create table if not exists documents (
    id uuid primary key default gen_random_uuid(),
    filename text not null,
    storage_path text not null,
    created_at timestamptz not null default now()
);

create table if not exists document_chunks (
    id uuid primary key default gen_random_uuid(),
    document_id uuid not null references documents(id) on delete cascade,
    content text not null,
    page_start integer not null,
    page_end integer not null,
    embedding vector(1536),
    created_at timestamptz not null default now()
);

create index if not exists document_chunks_embedding_idx
on document_chunks
using hnsw (embedding vector_cosine_ops);

create or replace function match_document_chunks(
    query_embedding vector(1536),
    match_count integer default 5
)
returns table (
    id uuid,
    document_id uuid,
    filename text,
    content text,
    page_start integer,
    page_end integer,
    similarity float
)
language sql stable
as $$
    select
        chunks.id,
        chunks.document_id,
        documents.filename,
        chunks.content,
        chunks.page_start,
        chunks.page_end,
        1 - (chunks.embedding <=> query_embedding) as similarity
    from document_chunks as chunks
    join documents on documents.id = chunks.document_id
    order by chunks.embedding <=> query_embedding
    limit match_count;
$$;
