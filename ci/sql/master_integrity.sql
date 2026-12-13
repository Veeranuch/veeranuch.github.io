-- Master data integrity (generic: works for the synthetic baseline in CI and for the real baseline in a private run).
-- Expected count is passed with: psql -v expect=48
\set ON_ERROR_STOP on
select set_config('mpu.expect',:'expect',false);
do $$ declare n int := current_setting('mpu.expect')::int; begin
 if (select count(*) from public.records) <> n then raise exception 'FAIL MD01 record count % <> %',(select count(*) from public.records),n; end if;
 if (select count(distinct id) from public.records) <> n then raise exception 'FAIL MD02 duplicate ids'; end if;
 if exists(select 1 from public.records where status::text<>'draft') then raise exception 'FAIL MD03 baseline contains a non-draft record before any publication'; end if;
 if (select count(*) from public.published_records) <> 0 then raise exception 'FAIL MD04 public snapshots exist before any publication'; end if;
 if exists(select 1 from public.records where coalesce(trim(data->>'title'),'')='') then raise exception 'FAIL MD05 record without title'; end if;
 if exists(select slug from public.records group by slug having count(*)>1) then raise exception 'FAIL MD06 duplicate slug'; end if;
 if exists(select 1 from public.records r where jsonb_typeof(r.data)<>'object') then raise exception 'FAIL MD07 data is not an object'; end if;
 if exists(select 1 from public.records r where r.data ? 'episode_list' and r.kind::text<>'series') then raise exception 'FAIL MD08 episode_list outside a series'; end if;
 if exists(select 1 from public.records r, jsonb_array_elements(case when jsonb_typeof(r.data->'episode_list')='array' then r.data->'episode_list' else '[]'::jsonb end) e where coalesce(e->>'id','')='' or coalesce(e->>'title','')='') then raise exception 'FAIL MD09 episode without id/title'; end if;
 if exists(select 1 from public.public_field_whitelist w where w.kind::text='series' and w.field in ('note','source','verified')) then raise exception 'FAIL MD10 internal field whitelisted'; end if;
 if not exists(select 1 from public.public_field_whitelist where kind::text='series' and field='episode_list') then raise exception 'FAIL MD11 episode_list not whitelisted'; end if;
 raise notice 'PASS master data integrity (% records)',n;
end $$;
