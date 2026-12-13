-- 018 (UAT-08 Series episodes). Episodes are CHILD entries of a Series record (data.episode_list), not top-level records.
--  * Each episode: stable id, number label (EP00, Special EP01 ...), title, short description, LinkedIn HTTPS URL, artwork (a document id),
--    optional supporting documents (document ids), display order (array order) and its own status draft | published.
--  * private.public_data() (the only way public snapshots are built) now keeps ONLY episodes whose status is 'published', rebuilt from an
--    explicit allow-list of fields; the URL must be an https LinkedIn address; artwork and documents must be published + Public + rights-cleared.
--    Draft episodes, internal notes, restricted artwork/documents and unconfirmed URLs can therefore never reach a public snapshot, whichever
--    way the parent Series is published, restored or rolled back.
--  * public.set_episode_status(): independent publication / unpublication of ONE episode. Records the change in the draft, and when the Series
--    is live it writes a new published version (all other content stays as it was published) and updates the snapshot at once.
--  * The legacy 'episodes' text field (one line per episode) is untouched and keeps working for existing data.
-- Backup / restore need no change: episodes live in records.data, and restore_snapshot rebuilds snapshots through public_data().
-- Prerequisites: 001-017. Not applied to mpu-staging by the builder.
begin;
insert into public.public_field_whitelist(kind, field) values ('series', 'episode_list') on conflict do nothing;

create or replace function private.ep_url_ok(u text) returns boolean
language sql immutable set search_path = '' as $$
  select coalesce(u ~* '^https://(www\.)?(linkedin\.com|lnkd\.in)(/[^[:space:]]*)?$', false)
$$;
revoke all on function private.ep_url_ok(text) from public;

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

create or replace function public.set_episode_status(p_series text, p_episode text, p_status text) returns int
language plpgsql security definer set search_path = '' as $$
declare r public.records%rowtype; ep jsonb; newdraft jsonb; pv jsonb; pl jsonb; newdata jsonb; v int; ttl text;
begin
  if not private.is_admin() then raise exception 'not authorised' using errcode = '42501'; end if;
  if p_status not in ('draft', 'published') then raise exception 'status must be draft or published'; end if;
  select * into r from public.records where id = p_series for update;
  if not found or r.kind <> 'series' then raise exception 'unknown series %', p_series; end if;
  if jsonb_typeof(r.data->'episode_list') is distinct from 'array' then raise exception 'this series has no episodes'; end if;
  select e into ep from jsonb_array_elements(r.data->'episode_list') e where e->>'id' = p_episode limit 1;
  if ep is null then raise exception 'unknown episode %', p_episode; end if;
  ttl := ep->>'title';
  if p_status = 'published' then
    if btrim(coalesce(ttl, '')) = '' then raise exception 'an episode needs a title before it can be published'; end if;
    if char_length(ttl) > 200 or char_length(coalesce(ep->>'desc', '')) > 600 then raise exception 'episode text is too long'; end if;
    if btrim(coalesce(ep->>'url', '')) <> '' and not private.ep_url_ok(ep->>'url') then
      raise exception 'the episode link must be an https LinkedIn address' using errcode = 'P0001'; end if;
  end if;
  select coalesce(jsonb_agg(case when e->>'id' = p_episode then jsonb_set(e, '{status}', to_jsonb(p_status)) else e end order by o), '[]'::jsonb)
    into newdraft from jsonb_array_elements(r.data->'episode_list') with ordinality t(e, o);
  update public.records set data = jsonb_set(data, '{episode_list}', newdraft) where id = p_series;
  if r.status = 'published' and r.published_version is not null then
    select data into pv from public.record_versions where record_id = p_series and version = r.published_version and state = 'published';
    if pv is null then raise exception 'the published version of % is missing', p_series; end if;
    -- other episodes keep exactly the content they were published with; the chosen one takes its saved draft content (or leaves)
    select coalesce(jsonb_agg(case when d.e->>'id' = p_episode then d.e else q.pe end order by d.o), '[]'::jsonb) into pl
      from jsonb_array_elements(newdraft) with ordinality d(e, o)
      left join lateral (select pe from jsonb_array_elements(case when jsonb_typeof(pv->'episode_list') = 'array' then pv->'episode_list' else '[]'::jsonb end) pe
                          where pe->>'id' = d.e->>'id' and pe->>'status' = 'published' limit 1) q on true
     where (d.e->>'id' = p_episode and p_status = 'published') or (d.e->>'id' <> p_episode and q.pe is not null);
    newdata := jsonb_set(pv, '{episode_list}', pl);
    if newdata is distinct from pv then
      select coalesce(max(version), 0) + 1 into v from public.record_versions where record_id = p_series and state = 'published';
      insert into public.record_versions(record_id, version, data, state, note, created_by)
      values (p_series, v, newdata, 'published', 'Episode ' || coalesce(ep->>'no', '') || ' ' || case when p_status = 'published' then 'published' else 'unpublished' end, (select auth.uid()));
      update public.published_records set version = v, data = private.public_data(r.kind, newdata), published_at = now() where record_id = p_series;
      update public.records set published_version = v, current_version = v where id = p_series;
    else v := r.published_version; end if;
  end if;
  insert into public.audit_log(actor, action, entity, entity_id, detail)
  values ((select auth.uid()), case when p_status = 'published' then 'EPISODE_PUBLISH' else 'EPISODE_UNPUBLISH' end, 'records', p_series,
          jsonb_build_object('episode', p_episode, 'title', ttl, 'version', v, 'live', r.status = 'published'));
  return v;
end $$;
revoke all on function public.set_episode_status(text, text, text) from public;
grant execute on function public.set_episode_status(text, text, text) to authenticated;

-- reconcile snapshots that already exist
update public.published_records pr set data = private.public_data(pr.kind, v.data)
  from public.records r
  join public.record_versions v on v.record_id = r.id and v.version = r.published_version and v.state = 'published'
 where pr.record_id = r.id and r.status = 'published';
commit;
