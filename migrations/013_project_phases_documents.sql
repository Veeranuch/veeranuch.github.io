-- 013 (UAT-13 Project Document Library by Phase). Minimum change:
--  * documents.description (admin-editable text; exposed publicly only through published_documents, i.e. only for published public files)
--  * the 'phases' field of a project becomes publishable (phase names + document ids; ids resolve publicly only for published documents)
--  * restore_snapshot carries documents.description (otherwise identical to 012)
-- Not applied to mpu-staging by the builder. Apply to mpu-qa for acceptance and to mpu-staging only on the owner's go.
begin;
alter table public.documents add column if not exists description text;
alter table public.documents drop constraint if exists documents_description_len;
alter table public.documents add constraint documents_description_len check (description is null or char_length(description) <= 600);
grant select (description) on public.documents to anon;
drop view if exists public.published_documents;
create view public.published_documents with (security_invoker = true) as
  select id, title, mime, size_bytes, public_path as storage_path, public_version as version, sanitized, description
    from public.documents
   where published and classification = 'public' and rights_cleared;
grant select on public.published_documents to anon, authenticated;
insert into public.public_field_whitelist(kind, field) values ('project','phases') on conflict do nothing;
create or replace function public.restore_snapshot(p jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare n_rec int; n_doc int; bad text;
begin
  if not private.is_admin() then raise exception 'not authorised' using errcode = '42501'; end if;
  if coalesce(p->>'format','') <> 'mpu-backup-2' then raise exception 'unsupported backup format'; end if;
  if jsonb_typeof(p->'records') <> 'array' or jsonb_typeof(p->'documents') <> 'array'
     or jsonb_typeof(p->'versions') <> 'array' or jsonb_typeof(p->'masters') <> 'array' then
    raise exception 'backup is incomplete';
  end if;
  -- integrity of publication state inside the backup itself
  select string_agg(x->>'id', ', ') into bad from jsonb_array_elements(p->'records') x
   where (x->>'status') = 'published'
     and ((x->>'kind') in ('course','book')
          or (x->>'published_version') is null
          or not exists (select 1 from jsonb_array_elements(p->'versions') v
                          where v->>'record_id' = x->>'id' and v->>'state' = 'published'
                            and (v->>'version') = (x->>'published_version')));
  if bad is not null then raise exception 'backup has inconsistent publication state for: %', bad; end if;
  select string_agg(x->>'id', ', ') into bad from jsonb_array_elements(p->'records') x
   where (x->>'status') <> 'published' and (x->>'published_version') is not null;
  if bad is not null then raise exception 'backup has a published version on an unpublished record: %', bad; end if;

  -- WP2-09: the database never removes publication authorisation while the public file is still reachable. Every object in the public
  -- bucket must be a published document of the backup; otherwise the file must be revoked (deleted) first and the restore is refused.
  select string_agg(o.name, ', ') into bad from storage.objects o
   where o.bucket_id = 'docs-public' and o.name not like '%/.emptyFolderPlaceholder' and o.name <> '.emptyFolderPlaceholder'
     and not exists (select 1 from jsonb_array_elements(p->'documents') d
                      where coalesce((d->>'published')::boolean, false) and d->>'public_path' = o.name);
  if bad is not null then
    raise exception 'public files must be revoked before the restore can remove their publication: %', bad using errcode = 'P0001';
  end if;

  delete from public.record_documents where true;
  delete from public.records where id not in (select x->>'id' from jsonb_array_elements(p->'records') x);
  insert into public.records(id, kind, slug, status, current_version, published_version, data, image_slot)
    select x->>'id', (x->>'kind')::public.record_kind, x->>'slug', (x->>'status')::public.record_status,
           (x->>'current_version')::int, (x->>'published_version')::int, x->'data', x->>'image_slot'
      from jsonb_array_elements(p->'records') x
  on conflict (id) do update set kind = excluded.kind, slug = excluded.slug, status = excluded.status,
    current_version = excluded.current_version, published_version = excluded.published_version,
    data = excluded.data, image_slot = excluded.image_slot;
  delete from public.record_versions where true;
  insert into public.record_versions(record_id, version, data, state, note, created_at)
    select x->>'record_id', (x->>'version')::int, x->'data', (x->>'state')::public.record_status, x->>'note',
           coalesce((x->>'created_at')::timestamptz, now())
      from jsonb_array_elements(p->'versions') x
     where exists (select 1 from public.records r where r.id = x->>'record_id');
  delete from public.master_lists where true;
  insert into public.master_lists(list_name, value, label, sort, active)
    select x->>'list_name', x->>'value', x->>'label', coalesce((x->>'sort')::int, 0), coalesce((x->>'active')::boolean, true)
      from jsonb_array_elements(p->'masters') x;
  delete from public.documents where id not in (select (x->>'id')::uuid from jsonb_array_elements(p->'documents') x);
  insert into public.documents(id, title, classification, rights_note, rights_cleared, mime, size_bytes, sha256, storage_path,
                               current_version, published, public_path, public_version, sanitized, description, created_at)
    select (x->>'id')::uuid, x->>'title', (x->>'classification')::public.doc_class, x->>'rights_note',
           coalesce((x->>'rights_cleared')::boolean, false), x->>'mime', (x->>'size_bytes')::bigint, x->>'sha256', x->>'storage_path',
           coalesce((x->>'current_version')::int, 1), coalesce((x->>'published')::boolean, false), x->>'public_path',
           (x->>'public_version')::int, coalesce((x->>'sanitized')::boolean, false), nullif(x->>'description',''), coalesce((x->>'created_at')::timestamptz, now())
      from jsonb_array_elements(p->'documents') x
  on conflict (id) do update set title = excluded.title, classification = excluded.classification, rights_note = excluded.rights_note,
    rights_cleared = excluded.rights_cleared, mime = excluded.mime, size_bytes = excluded.size_bytes, sha256 = excluded.sha256,
    storage_path = excluded.storage_path, current_version = excluded.current_version, published = excluded.published,
    public_path = excluded.public_path, public_version = excluded.public_version, sanitized = excluded.sanitized, description = excluded.description;
  -- public snapshot = the stored PUBLISHED version of each published record, whitelisted fields only
  delete from public.published_records where true;
  insert into public.published_records(record_id, kind, slug, version, data, image_slot, published_at)
    select r.id, r.kind, r.slug, r.published_version,
           coalesce((select jsonb_object_agg(k, val) from jsonb_each(v.data) e(k, val)
                      where exists (select 1 from public.public_field_whitelist w where w.kind = r.kind and w.field = e.k)), '{}'::jsonb),
           r.image_slot, v.created_at
      from public.records r
      join public.record_versions v on v.record_id = r.id and v.version = r.published_version and v.state = 'published'
     where r.status = 'published';
  select count(*) into n_rec from public.records;
  select count(*) into n_doc from public.documents;
  insert into public.audit_log(actor, action, entity, entity_id, detail)
  values ((select auth.uid()), 'RESTORE', 'backup', null, jsonb_build_object('records', n_rec, 'documents', n_doc, 'exported', p->>'exported'));
  return jsonb_build_object('records', n_rec, 'documents', n_doc);
end $$;
revoke all on function public.restore_snapshot(jsonb) from public;
grant execute on function public.restore_snapshot(jsonb) to authenticated;
commit;
