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
