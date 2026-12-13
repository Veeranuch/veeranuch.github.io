-- 019 (CR-01 Shared Lifecycle & Deliverable Management for My Lab).
-- The existing Project lifecycle engine (data.phases = [{id,name,desc?,docs:[document ids]}]) is reused for Solutions, Challenges & Hackathons and Games & Simulations.
-- No new engine, table or column: only (1) 'phases' becomes a publishable field for those three kinds, and (2) the public snapshot copies a phase through an explicit
-- allow-list (id, name, desc, docs) so no other key stored on a phase can ever reach the public view. Document filtering is unchanged: a phase document is public only
-- when it is published AND Public AND rights-cleared; a phase without a public document is not shown. External HTTPS links are ordinary link documents (migration 015).
-- Existing data is not modified; existing public snapshots are reconciled at the end.
begin;
insert into public.public_field_whitelist(kind, field) values ('solution','phases'),('challenge','phases'),('game','phases') on conflict do nothing;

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
        select jsonb_agg(jsonb_strip_nulls(jsonb_build_object('id', p->>'id', 'name', p->>'name', 'desc', nullif(p->>'desc', ''), 'docs', f.docs)) order by o)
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
  if clean ? 'episode_list' then
    if jsonb_typeof(clean->'episode_list') = 'array' then
      clean := jsonb_set(clean, '{episode_list}', coalesce((
        select jsonb_agg(s.pub order by s.o)
          from (select t.o, jsonb_strip_nulls(jsonb_build_object(
                  'id', e->>'id', 'no', e->>'no', 'special', (e->>'special') = 'true',
                  'title', e->>'title', 'desc', nullif(e->>'desc', ''),
                  'url', case when private.ep_url_ok(e->>'url') then e->>'url' end,
                  'art', case when private.doc_public(e->>'art') then e->>'art' end,
                  'docs', (select coalesce(jsonb_agg(x order by ord), '[]'::jsonb)
                             from jsonb_array_elements(case when jsonb_typeof(e->'docs') = 'array' then e->'docs' else '[]'::jsonb end) with ordinality u(x, ord)
                            where jsonb_typeof(x) = 'string' and private.doc_public(x #>> '{}')))) pub
                  from jsonb_array_elements(clean->'episode_list') with ordinality t(e, o)
                 where jsonb_typeof(e) = 'object' and e->>'status' = 'published'
                   and btrim(coalesce(e->>'id', '')) <> '' and btrim(coalesce(e->>'title', '')) <> '') s), '[]'::jsonb));
    else clean := clean - 'episode_list'; end if;
  end if;
  return clean;
end $$;
revoke all on function private.public_data(public.record_kind, jsonb) from public;

-- reconcile snapshots that already exist (idempotent)
update public.published_records pr set data = private.public_data(pr.kind, v.data)
  from public.records r
  join public.record_versions v on v.record_id = r.id and v.version = r.published_version and v.state = 'published'
 where pr.record_id = r.id and r.status = 'published';
commit;
