-- 007: documents in standard Supabase Storage. The master copy of every file stays in the PRIVATE bucket; a public copy exists only
-- while the document is published (public_path). Also lets published record snapshots carry document/image ids (ids only; anon can
-- resolve only documents that are published, public and rights-cleared).
drop view public.published_documents;
alter table public.documents drop constraint doc_publish_rules;
alter table public.documents drop column storage_bucket;
alter table public.documents
  add column public_path text,
  add column public_version int,
  add column sanitized boolean not null default false;
alter table public.documents add constraint doc_publish_rules check
  (not published or (classification = 'public' and rights_cleared and public_path is not null));
grant select (public_path, public_version, sanitized) on public.documents to anon;
create view public.published_documents with (security_invoker = true) as
  select id, title, mime, size_bytes, public_path as storage_path, public_version as version, sanitized
    from public.documents
   where published and classification = 'public' and rights_cleared;
grant select on public.published_documents to anon, authenticated;

insert into public.public_field_whitelist(kind, field)
select k, f from unnest(enum_range(null::public.record_kind)) k, (values ('docs'), ('image')) v(f)
on conflict do nothing;

-- Buckets (limits mirror the admin checks: PDF/PNG/JPG/WebP, 20 MB max)
insert into storage.buckets(id, name, public, file_size_limit, allowed_mime_types) values
  ('docs-private', 'docs-private', false, 20971520, array['application/pdf','image/png','image/jpeg','image/webp']),
  ('docs-public',  'docs-public',  true,  20971520, array['application/pdf','image/png','image/jpeg','image/webp'])
on conflict (id) do update set public = excluded.public, file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;

-- Only an MFA-verified admin touches objects through the API. Public bucket reads need no policy (public URL); no listing for anon.
create policy st_priv_admin on storage.objects for all to authenticated
  using (bucket_id = 'docs-private' and private.is_admin())
  with check (bucket_id = 'docs-private' and private.is_admin());
create policy st_pub_admin on storage.objects for all to authenticated
  using (bucket_id = 'docs-public' and private.is_admin())
  with check (bucket_id = 'docs-public' and private.is_admin());
