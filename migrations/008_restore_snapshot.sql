-- 008: manual restore. One atomic admin-only call replaces records, version history, master lists and document rows from a backup
-- (format mpu-backup-2) and rebuilds the public snapshot from the restored published records. The audit log is never restored
-- (append-only); the restore itself is logged. Files are uploaded by the client before this call.
create function public.restore_snapshot(p jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare n_rec int; n_doc int;
begin
  if not private.is_admin() then raise exception 'not authorised' using errcode = '42501'; end if;
  if coalesce(p->>'format','') <> 'mpu-backup-2' then raise exception 'unsupported backup format'; end if;
  if jsonb_typeof(p->'records') <> 'array' or jsonb_typeof(p->'documents') <> 'array'
     or jsonb_typeof(p->'versions') <> 'array' or jsonb_typeof(p->'masters') <> 'array' then
    raise exception 'backup is incomplete';
  end if;
  delete from public.record_documents;
  delete from public.records where id not in (select x->>'id' from jsonb_array_elements(p->'records') x);
  insert into public.records(id, kind, slug, status, current_version, published_version, data, image_slot)
    select x->>'id', (x->>'kind')::public.record_kind, x->>'slug', (x->>'status')::public.record_status,
           (x->>'current_version')::int, (x->>'published_version')::int, x->'data', x->>'image_slot'
      from jsonb_array_elements(p->'records') x
  on conflict (id) do update set kind = excluded.kind, slug = excluded.slug, status = excluded.status,
    current_version = excluded.current_version, published_version = excluded.published_version,
    data = excluded.data, image_slot = excluded.image_slot;
  delete from public.record_versions;
  insert into public.record_versions(record_id, version, data, state, note, created_at)
    select x->>'record_id', (x->>'version')::int, x->'data', (x->>'state')::public.record_status, x->>'note',
           coalesce((x->>'created_at')::timestamptz, now())
      from jsonb_array_elements(p->'versions') x
     where exists (select 1 from public.records r where r.id = x->>'record_id');
  delete from public.master_lists;
  insert into public.master_lists(list_name, value, label, sort, active)
    select x->>'list_name', x->>'value', x->>'label', coalesce((x->>'sort')::int, 0), coalesce((x->>'active')::boolean, true)
      from jsonb_array_elements(p->'masters') x;
  delete from public.documents where id not in (select (x->>'id')::uuid from jsonb_array_elements(p->'documents') x);
  insert into public.documents(id, title, classification, rights_note, rights_cleared, mime, size_bytes, sha256, storage_path,
                               current_version, published, public_path, public_version, sanitized, created_at)
    select (x->>'id')::uuid, x->>'title', (x->>'classification')::public.doc_class, x->>'rights_note',
           coalesce((x->>'rights_cleared')::boolean, false), x->>'mime', (x->>'size_bytes')::bigint, x->>'sha256', x->>'storage_path',
           coalesce((x->>'current_version')::int, 1), coalesce((x->>'published')::boolean, false), x->>'public_path',
           (x->>'public_version')::int, coalesce((x->>'sanitized')::boolean, false), coalesce((x->>'created_at')::timestamptz, now())
      from jsonb_array_elements(p->'documents') x
  on conflict (id) do update set title = excluded.title, classification = excluded.classification, rights_note = excluded.rights_note,
    rights_cleared = excluded.rights_cleared, mime = excluded.mime, size_bytes = excluded.size_bytes, sha256 = excluded.sha256,
    storage_path = excluded.storage_path, current_version = excluded.current_version, published = excluded.published,
    public_path = excluded.public_path, public_version = excluded.public_version, sanitized = excluded.sanitized;
  delete from public.published_records;
  insert into public.published_records(record_id, kind, slug, version, data, image_slot)
    select r.id, r.kind, r.slug, r.published_version,
           coalesce((select jsonb_object_agg(k, v) from jsonb_each(r.data) e(k, v)
                      where exists (select 1 from public.public_field_whitelist w where w.kind = r.kind and w.field = e.k)), '{}'::jsonb),
           r.image_slot
      from public.records r where r.status = 'published' and r.published_version is not null;
  select count(*) into n_rec from public.records;
  select count(*) into n_doc from public.documents;
  insert into public.audit_log(actor, action, entity, entity_id, detail)
  values ((select auth.uid()), 'RESTORE', 'backup', null, jsonb_build_object('records', n_rec, 'documents', n_doc, 'exported', p->>'exported'));
  return jsonb_build_object('records', n_rec, 'documents', n_doc);
end $$;
revoke all on function public.restore_snapshot(jsonb) from public;
grant execute on function public.restore_snapshot(jsonb) to authenticated;
