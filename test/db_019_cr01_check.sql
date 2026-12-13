-- CR-01 server-side checks (local PostgreSQL 16, migrations 001-019): the shared lifecycle engine for My Lab kinds. Output lines "PASS ..." or an exception.
\set ON_ERROR_STOP 1
insert into auth.users(id,email) values ('11111111-1111-1111-1111-111111111111','qa@x') on conflict do nothing;
insert into public.admin_users(user_id,role) values ('11111111-1111-1111-1111-111111111111','owner') on conflict do nothing;
grant usage on schema public, private to authenticated, anon;
grant all on all tables in schema public to authenticated; grant all on all sequences in schema public to authenticated;
grant execute on all functions in schema public to authenticated; grant execute on all functions in schema private to authenticated;
grant all on storage.objects to authenticated; grant select on public.published_records, public.published_documents to anon;
select set_config('request.jwt.claims','{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated","aal":"aal2"}',false);
create function pg_temp.qid(k text) returns text language sql immutable as $$ select case k when 'solution' then 'QL91' when 'challenge' then 'QL92' when 'game' then 'QL93' else 'QL94' end $$;
set role authenticated;
insert into public.documents(id,title,description,classification,rights_cleared,mime,size_bytes,storage_path,external_url,published,public_path,public_version) values
 ('b0000000-0000-0000-0000-000000000001','Charter public pdf','d','public',true,'application/pdf',10,'p/v1.pdf',null,true,'p/v1.pdf',1),
 ('b0000000-0000-0000-0000-000000000002','Minutes private pdf','SECRETDOC','private',false,'application/pdf',10,'q/v1.pdf',null,false,null,null),
 ('b0000000-0000-0000-0000-000000000003','Demo link public','d','public',true,'text/uri-list',1,'link:b3','https://example.org/demo',true,null,null),
 ('b0000000-0000-0000-0000-000000000004','Draft public pdf','d','public',false,'application/pdf',10,'r/v1.pdf',null,false,null,null),
 ('b0000000-0000-0000-0000-000000000005','Secret link','d','confidential',false,'text/uri-list',1,'link:b5','https://secret.example.org/x',false,null,null);
-- one fixture per My Lab kind + one project (regression of the original engine)
insert into public.records(id,kind,slug,status,data)
select pg_temp.qid(k), k::public.record_kind, 'ql-'||k, 'draft',
 jsonb_build_object('title','QA '||k,'overview','o','note','INTERNAL NOTE',
  'docs',jsonb_build_array('b0000000-0000-0000-0000-000000000001','b0000000-0000-0000-0000-000000000002','b0000000-0000-0000-0000-000000000003','b0000000-0000-0000-0000-000000000004','b0000000-0000-0000-0000-000000000005'),
  'phases',jsonb_build_array(
   jsonb_build_object('id','ph1','name','Own wording one','desc','Phase one description','secret','PHASESECRET','docs',jsonb_build_array('b0000000-0000-0000-0000-000000000001','b0000000-0000-0000-0000-000000000002','b0000000-0000-0000-0000-000000000003')),
   jsonb_build_object('id','ph2','name','Hidden phase','desc','must stay hidden','docs',jsonb_build_array('b0000000-0000-0000-0000-000000000004','b0000000-0000-0000-0000-000000000005')),
   jsonb_build_object('id','ph3','name','Empty phase','docs','[]'::jsonb)))
from unnest(array['solution','challenge','game','project']) k;
\echo --- K1 whitelist
do $$ begin
 if (select count(*) from public.public_field_whitelist where field='phases' and kind::text in ('solution','challenge','game','project'))<>4 then raise exception 'FAIL K1 phases not whitelisted for all four kinds'; end if;
 raise notice 'PASS K1: phases whitelisted for project, solution, challenge, game'; end $$;
select public.publish_record(pg_temp.qid(k),'initial') from unnest(array['solution','challenge','game','project']) k;
\echo --- K2 public snapshot per kind
do $$ declare k text; d jsonb; begin
 foreach k in array array['solution','challenge','game','project'] loop
  select data into d from public.published_records where record_id=pg_temp.qid(k);
  if jsonb_array_length(d->'phases')<>1 then raise exception 'FAIL K2 % expected one visible phase, got %',k,d->'phases'; end if;
  if (d->'phases'->0->>'name')<>'Own wording one' or (d->'phases'->0->>'desc')<>'Phase one description' then raise exception 'FAIL K2 % name/desc lost',k; end if;
  if jsonb_array_length(d->'phases'->0->'docs')<>2 then raise exception 'FAIL K2 % expected 2 public docs (pdf + link)',k; end if;
  if d::text ~ 'SECRETDOC|PHASESECRET|INTERNAL|b0000000-0000-0000-0000-000000000002|b0000000-0000-0000-0000-000000000004|b0000000-0000-0000-0000-000000000005|Hidden phase|Empty phase|must stay hidden' then raise exception 'FAIL K2 % leak: %',k,d; end if;
  if (d->'phases'->0) ? 'secret' then raise exception 'FAIL K2 % phase allow-list',k; end if;
  if d ? 'note' then raise exception 'FAIL K2 % note',k; end if;
  if jsonb_array_length(d->'docs')<>2 then raise exception 'FAIL K2 % top-level docs filter',k; end if;
 end loop;
 raise notice 'PASS K2: all four kinds publish only public phase documents; private/draft/unrights docs, empty phases, unknown phase keys and notes never public'; end $$;
\echo --- K3 anonymous access
set role anon;
do $$ declare n int; begin
 select count(*) into n from public.published_records where record_id like 'QL9%'; if n<>4 then raise exception 'FAIL K3a anon cannot read snapshots'; end if;
 begin perform 1 from public.records limit 1; raise exception 'FAIL K3b anon read records'; exception when insufficient_privilege then null; end;
 raise notice 'PASS K3: anon reads snapshots only, not records'; end $$;
set role authenticated;
\echo --- K4 document unpublish propagates (all kinds)
update public.documents set published=false where id='b0000000-0000-0000-0000-000000000003';
do $$ declare k text; d jsonb; begin
 foreach k in array array['solution','challenge','game','project'] loop
  select data into d from public.published_records where record_id=pg_temp.qid(k);
  if d::text like '%b0000000-0000-0000-0000-000000000003%' then raise exception 'FAIL K4 % unpublished link still public',k; end if;
 end loop; raise notice 'PASS K4: unpublishing a link or file removes it from every public snapshot at once'; end $$;
update public.documents set published=true where id='b0000000-0000-0000-0000-000000000003';
\echo --- K5 unsaved draft edits stay private; version history; rollback
update public.records set data=jsonb_set(data,'{phases,0,name}','"DRAFT RENAME"') where id='QL91';
do $$ begin if (select data::text from public.published_records where record_id='QL91') like '%DRAFT RENAME%' then raise exception 'FAIL K5a draft edit public'; end if; raise notice 'PASS K5a: unpublished edits stay private'; end $$;
select public.publish_record('QL91','rename');
update public.records set data=(select data from public.record_versions where record_id='QL91' and version=1) where id='QL91';
select public.publish_record('QL91','rollback to v1');
do $$ declare d jsonb; begin
 select data into d from public.published_records where record_id='QL91';
 if (d->'phases'->0->>'name')<>'Own wording one' then raise exception 'FAIL K5b rollback did not restore phase name'; end if;
 if (select count(*) from public.record_versions where record_id='QL91')<3 then raise exception 'FAIL K5c history not kept'; end if;
 raise notice 'PASS K5: version history kept; rollback restores earlier phases and filtering still applies'; end $$;
\echo --- K6 backup + restore round trip keeps phases, order, snapshot
create temp table bk as select jsonb_build_object('format','mpu-backup-2','exported','t',
  'records',(select jsonb_agg(to_jsonb(r)) from public.records r),'versions',(select coalesce(jsonb_agg(to_jsonb(v)),'[]') from public.record_versions v),
  'documents',(select coalesce(jsonb_agg(to_jsonb(d)),'[]') from public.documents d),'masters',(select coalesce(jsonb_agg(to_jsonb(m)),'[]') from public.master_lists m)) j;
create temp table before as select (select md5(string_agg(id||data::text,'|' order by id)) from public.records where id like 'QL9%') a,
  (select md5(string_agg(record_id||data::text,'|' order by record_id)) from public.published_records where record_id like 'QL9%') b;
update public.records set data=data-'phases' where id like 'QL9%';
delete from public.published_records where record_id like 'QL9%';
select public.restore_snapshot(j) from bk;
do $$ declare ra text; rb text; begin
 select md5(string_agg(id||data::text,'|' order by id)) into ra from public.records where id like 'QL9%';
 select md5(string_agg(record_id||data::text,'|' order by record_id)) into rb from public.published_records where record_id like 'QL9%';
 if ra<>(select a from before) or rb is distinct from (select b from before) then raise exception 'FAIL K6 restore differs'; end if;
 raise notice 'PASS K6: restore returns identical phases and identical public snapshots'; end $$;
\echo --- K7 phase order is array order; non-array phases cannot leak
update public.records set data=jsonb_set(data,'{phases}','[{"id":"a","name":"Z first","docs":["b0000000-0000-0000-0000-000000000001"]},{"id":"b","name":"A second","docs":["b0000000-0000-0000-0000-000000000003"]}]') where id='QL93';
select public.publish_record('QL93','order');
update public.records set data=jsonb_set(data,'{phases}','"not an array"') where id='QL92';
select public.publish_record('QL92','bad');
do $$ begin
 if (select data->'phases'->0->>'name' from public.published_records where record_id='QL93')<>'Z first' then raise exception 'FAIL K7a order'; end if;
 if (select data->'phases' from public.published_records where record_id='QL92')::text<>'[]' then raise exception 'FAIL K7b malformed phases'; end if;
 raise notice 'PASS K7: display order = array order; malformed phases publish as empty'; end $$;
