-- APPLIED to mpu-staging 2026-12-12.
update public.record_versions set version = 0 where version = 1 and state = 'draft' and note like 'initial import%';
update public.records set current_version = 0 where published_version is null;
drop function public.publish_record(text);
create function public.publish_record(p_id text, p_note text default null) returns int
language plpgsql security definer set search_path = '' as $$
declare r public.records%rowtype; clean jsonb; v int;
begin
  if not private.is_admin() then raise exception 'not authorised' using errcode = '42501'; end if;
  select * into r from public.records where id = p_id for update;
  if not found then raise exception 'unknown record %', p_id; end if;
  if r.kind in ('course','book') then
    raise exception 'Course and Book stay Draft until owner decision O-23' using errcode = 'P0001';
  end if;
  select coalesce(jsonb_object_agg(k, val), '{}'::jsonb) into clean
    from jsonb_each(r.data) as e(k, val)
   where exists (select 1 from public.public_field_whitelist w where w.kind = r.kind and w.field = e.k);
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

create or replace function public.unpublish_record(p_id text) returns void
language plpgsql security definer set search_path = '' as $$
declare t text;
begin
  if not private.is_admin() then raise exception 'not authorised' using errcode = '42501'; end if;
  select data->>'title' into t from public.records where id = p_id;
  delete from public.published_records where record_id = p_id;
  update public.records set status = 'unpublished', published_version = null where id = p_id;
  insert into public.audit_log(actor, action, entity, entity_id, detail)
  values ((select auth.uid()), 'UNPUBLISH', 'records', p_id, jsonb_build_object('title', t));
end $$;

create function private.touch_record() returns trigger
language plpgsql set search_path = '' as $$
begin new.updated_at = now(); new.updated_by = (select auth.uid()); return new; end $$;
create trigger records_touch before update on public.records
  for each row execute function private.touch_record();

create or replace function private.audit_row() returns trigger
language plpgsql security definer set search_path = '' as $$
declare n jsonb := to_jsonb(new); o jsonb := to_jsonb(old);
begin
  insert into public.audit_log(actor, action, entity, entity_id, detail)
  values ((select auth.uid()), tg_op, tg_table_name,
          coalesce(n->>'id', o->>'id'),
          jsonb_build_object('status', coalesce(n->>'status', o->>'status'),
                             'title', coalesce(n->'data'->>'title', o->'data'->>'title', n->>'title', o->>'title')));
  return coalesce(new, old);
end $$;
