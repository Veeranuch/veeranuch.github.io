-- 015 (V4.9.8). Server-side confidentiality of document references + external URL deliverables (UAT-14).
--  * documents.external_url: a hosted-website / online-document deliverable is a documents row (no file, https URL), so it reuses
--    classification, rights, publish/unpublish, audit, backup/restore and the public view unchanged.
--  * private.public_data(): the only way public snapshots are built. Whitelisted fields, then every document reference
--    (docs, image, phases[].docs, episodes "doc:ID") is reduced to documents that are published AND Public AND rights-cleared.
--    Phases left without any such document are dropped.
--  * publish_record and restore_snapshot use it; a trigger on documents refreshes snapshots when a document is published,
--    unpublished, reclassified or loses rights clearance. Existing published snapshots are reconciled at the end.
-- Prerequisites: migrations 001-014 applied. Not applied to mpu-staging by the builder.
begin;
alter table public.documents add column if not exists external_url text;
alter table public.documents drop constraint if exists documents_external_https;
alter table public.documents add constraint documents_external_https check (external_url is null or external_url ~* '^https://[^[:space:]]+$');
alter table public.documents drop constraint if exists documents_size_bytes_check;
alter table public.documents drop constraint if exists documents_size_check;
alter table public.documents add constraint documents_size_check check (size_bytes > 0 or external_url is not null);
alter table public.documents drop constraint if exists doc_publish_rules;
alter table public.documents add constraint doc_publish_rules check
  (not published or (classification = 'public' and rights_cleared and (public_path is not null or external_url is not null)));
grant select (external_url) on public.documents to anon;
drop view if exists public.published_documents;
create view public.published_documents with (security_invoker = true) as
  select id, title, mime, size_bytes, public_path as storage_path, public_version as version, sanitized, description, external_url
    from public.documents
   where published and classification = 'public' and rights_cleared;
grant select on public.published_documents to anon, authenticated;

create or replace function private.doc_public(p_id text) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.documents d where d.id::text = p_id and d.published and d.classification = 'public' and d.rights_cleared)
$$;
create or replace function private.strip_ep(l text) returns text
language sql stable security definer set search_path = '' as $$
  select coalesce(string_agg(p, ' | ' order by n), '')
    from (select btrim(x) p, n from unnest(string_to_array(l, '|')) with ordinality t(x, n)) s
   where n = 1 or p !~* '^doc:' or private.doc_public(btrim(substr(p, 5)))
$$;
create or replace function private.public_data(p_kind public.record_kind, p_data jsonb) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare clean jsonb;
begin
  select coalesce(jsonb_object_agg(k, val), '{}'::jsonb) into clean
    from jsonb_each(p_data) as e(k, val)
   where exists (select 1 from public.public_field_whitelist w where w.kind = p_kind and w.field = e.k);
  if clean ? 'docs' then
    if jsonb_typeof(clean->'docs') = 'array' then
      clean := jsonb_set(clean, '{docs}', coalesce((select jsonb_agg(x order by o) from jsonb_array_elements(clean->'docs') with ordinality t(x, o)
                 where jsonb_typeof(x) = 'string' and private.doc_public(x #>> '{}')), '[]'::jsonb));
    else clean := clean - 'docs'; end if;
  end if;
  if clean ? 'image' and (jsonb_typeof(clean->'image') <> 'string' or not private.doc_public(clean->>'image')) then clean := clean - 'image'; end if;
  if clean ? 'phases' then
    if jsonb_typeof(clean->'phases') = 'array' then
      clean := jsonb_set(clean, '{phases}', coalesce((
        select jsonb_agg(jsonb_set(p, '{docs}', f.docs) order by o)
          from jsonb_array_elements(clean->'phases') with ordinality t(p, o)
          cross join lateral (select coalesce(jsonb_agg(x order by ord), '[]'::jsonb) docs
                                from jsonb_array_elements(case when jsonb_typeof(p->'docs') = 'array' then p->'docs' else '[]'::jsonb end) with ordinality u(x, ord)
                               where jsonb_typeof(x) = 'string' and private.doc_public(x #>> '{}')) f
         where jsonb_typeof(p) = 'object' and jsonb_array_length(f.docs) > 0), '[]'::jsonb));
    else clean := clean - 'phases'; end if;
  end if;
  if clean ? 'episodes' then
    if jsonb_typeof(clean->'episodes') = 'string' then
      clean := jsonb_set(clean, '{episodes}', to_jsonb(coalesce((select string_agg(private.strip_ep(l), E'\n' order by n)
                 from regexp_split_to_table(clean->>'episodes', E'\r?\n') with ordinality s(l, n)), '')));
    else clean := clean - 'episodes'; end if;
  end if;
  return clean;
end $$;
revoke all on function private.doc_public(text), private.strip_ep(text), private.public_data(public.record_kind, jsonb) from public;

create or replace function private.docs_refresh() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  update public.published_records pr set data = private.public_data(pr.kind, v.data)
    from public.records r
    join public.record_versions v on v.record_id = r.id and v.version = r.published_version and v.state = 'published'
   where pr.record_id = r.id and r.status = 'published' and v.data::text like '%' || new.id::text || '%';
  return null;
end $$;
revoke all on function private.docs_refresh() from public;
drop trigger if exists documents_refresh on public.documents;
create trigger documents_refresh after update on public.documents for each row
  when (old.published is distinct from new.published or old.classification is distinct from new.classification or old.rights_cleared is distinct from new.rights_cleared)
  execute function private.docs_refresh();

create or replace function public.publish_record(p_id text, p_note text default null) returns int
language plpgsql security definer set search_path = '' as $$
declare r public.records%rowtype; clean jsonb; v int;
begin
  if not private.is_admin() then raise exception 'not authorised' using errcode = '42501'; end if;
  select * into r from public.records where id = p_id for update;
  if not found then raise exception 'unknown record %', p_id; end if;
  if r.kind in ('course','book') then
    raise exception 'Course and Book stay Draft until owner decision O-23' using errcode = 'P0001';
  end if;
  clean := private.public_data(r.kind, r.data);
  select coalesce(max(version), 0) + 1 into v from public.record_versions where record_id = p_id and state = 'published';
  insert into public.record_versions(record_id, version, data, state, note, created_by)
  values (p_id, v, r.data, 'published', p_note, (select auth.uid()));
  insert into public.published_records(record_id, kind, slug, version, data, image_slot)
  values (r.id, r.kind, r.slug, v, clean, r.image_slot)
  on conflict (record_id) do update
    set slug = excluded.slug, version = excluded.version, data = excluded.data,
        image_slot = excluded.image_slot, published_at = now();
  update public.records set status = 'published', published_version = v, current_version = v where id = p_id;
  insert into public.audit_log(actor, action, entity, entity_id, detail)
  values ((select auth.uid()), 'PUBLISH', 'records', p_id,
          jsonb_build_object('version', v, 'title', r.data->>'title', 'note', p_note));
  return v;
end $$;
revoke all on function public.publish_record(text, text) from public;
grant execute on function public.publish_record(text, text) to authenticated;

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
                               current_version, published, public_path, public_version, sanitized, description, external_url, created_at)
    select (x->>'id')::uuid, x->>'title', (x->>'classification')::public.doc_class, x->>'rights_note',
           coalesce((x->>'rights_cleared')::boolean, false), x->>'mime', (x->>'size_bytes')::bigint, x->>'sha256', x->>'storage_path',
           coalesce((x->>'current_version')::int, 1), coalesce((x->>'published')::boolean, false), x->>'public_path',
           (x->>'public_version')::int, coalesce((x->>'sanitized')::boolean, false), nullif(x->>'description',''), nullif(x->>'external_url',''), coalesce((x->>'created_at')::timestamptz, now())
      from jsonb_array_elements(p->'documents') x
  on conflict (id) do update set title = excluded.title, classification = excluded.classification, rights_note = excluded.rights_note,
    rights_cleared = excluded.rights_cleared, mime = excluded.mime, size_bytes = excluded.size_bytes, sha256 = excluded.sha256,
    storage_path = excluded.storage_path, current_version = excluded.current_version, published = excluded.published,
    public_path = excluded.public_path, public_version = excluded.public_version, sanitized = excluded.sanitized, description = excluded.description, external_url = excluded.external_url;
  -- public snapshot = the stored PUBLISHED version of each published record, whitelisted fields only
  delete from public.published_records where true;
  insert into public.published_records(record_id, kind, slug, version, data, image_slot, published_at)
    select r.id, r.kind, r.slug, r.published_version,
           private.public_data(r.kind, v.data),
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

-- reconcile snapshots that already exist
update public.published_records pr set data = private.public_data(pr.kind, v.data)
  from public.records r
  join public.record_versions v on v.record_id = r.id and v.version = r.published_version and v.state = 'published'
 where pr.record_id = r.id and r.status = 'published';
commit;
