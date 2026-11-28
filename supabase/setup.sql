create extension if not exists vector;

create table if not exists documents (
  id          uuid primary key default gen_random_uuid(),
  name        text not null,
  type        text,
  file_path   text,
  status      text default 'processing',
  error       text,
  created_at  timestamptz default now()
);

create table if not exists chunks (
  id           uuid primary key default gen_random_uuid(),
  document_id  uuid references documents(id) on delete cascade,
  content      text not null,
  page         int,
  embedding    vector(384)
);

create index if not exists chunks_embedding_idx
on chunks using hnsw (embedding vector_cosine_ops);

create or replace function match_chunks(query_embedding vector(384), match_count int)
returns table (id uuid, document_id uuid, name text, type text, content text, page int, distance float)
language sql stable as $$
  select c.id, c.document_id, d.name, d.type, c.content, c.page,
         (c.embedding <=> query_embedding) as distance
  from chunks c
  join documents d on d.id = c.document_id and d.status = 'indexed'
  order by c.embedding <=> query_embedding
  limit match_count;
$$;

grant select, insert, update, delete on documents to anon, authenticated, service_role;
grant select, insert, update, delete on chunks to anon, authenticated, service_role;
grant execute on function match_chunks(vector(384), int) to anon, authenticated, service_role;

insert into storage.buckets (id, name, public)
values ('documents', 'documents', false)
on conflict (id) do nothing;

drop policy if exists documents_backend_all on storage.objects;
create policy documents_backend_all
on storage.objects
for all
to anon, authenticated, service_role
using (bucket_id = 'documents')
with check (bucket_id = 'documents');

notify pgrst, 'reload schema';
