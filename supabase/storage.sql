insert into storage.buckets (id, name, public)
values ('university-documents', 'university-documents', false)
on conflict (id) do nothing;
