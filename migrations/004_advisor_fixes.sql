-- APPLIED to mpu-staging 2026-12-12 (via connector). Fix lint 0010: published_documents becomes security_invoker; anon gets column-level SELECT + RLS policy limited to published public rights-cleared documents.
drop view public.published_documents;
grant select (id, title, mime, size_bytes, storage_path) on public.documents to anon;
create policy pub_read_docs on public.documents for select to anon
  using (published and classification = 'public' and rights_cleared);
create view public.published_documents with (security_invoker = true) as
  select id, title, mime, size_bytes, storage_path
    from public.documents
   where published and classification = 'public' and rights_cleared;
grant select on public.published_documents to anon, authenticated;
-- Fix lint 0011
alter function private.audit_immutable() set search_path = '';
