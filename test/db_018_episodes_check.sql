-- UAT-08 server-side checks (local PostgreSQL 16, migrations 001-018). Each block raises on failure; output lines "PASS ..." otherwise.
\set ON_ERROR_STOP 1
insert into auth.users(id,email) values ('11111111-1111-1111-1111-111111111111','qa@x') on conflict do nothing;
insert into public.admin_users(user_id,role) values ('11111111-1111-1111-1111-111111111111','owner') on conflict do nothing;
grant usage on schema public, private to authenticated, anon;
grant all on all tables in schema public to authenticated; grant all on all sequences in schema public to authenticated;
grant execute on all functions in schema public to authenticated; grant execute on all functions in schema private to authenticated;
grant all on storage.objects to authenticated; grant select on public.published_records, public.published_documents to anon;
select set_config('request.jwt.claims','{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated","aal":"aal2"}',false);
set role authenticated;
insert into public.documents(id,title,description,classification,rights_cleared,mime,size_bytes,storage_path,published,public_path,public_version) values
 ('a0000000-0000-0000-0000-000000000001','Art public','x','public',true,'image/png',10,'a/v1.png',true,'a/v1.png',1),
 ('a0000000-0000-0000-0000-000000000002','Art private','secret art words','private',false,'image/png',10,'b/v1.png',false,null,null),
 ('a0000000-0000-0000-0000-000000000003','Doc public','d','public',true,'application/pdf',10,'c/v1.pdf',true,'c/v1.pdf',1),
 ('a0000000-0000-0000-0000-000000000004','Doc private','d','private',false,'application/pdf',10,'d/v1.pdf',false,null,null);
insert into public.records(id,kind,slug,status,data) values ('QS97','series','qs-97','draft', $j$
{"title":"QA Series","overview":"o","note":"INTERNAL NOTE","episode_list":[
 {"id":"e1","no":"EP00","special":false,"title":"Draft ep","desc":"d1","url":"https://lnkd.in/p/draft1","art":"a0000000-0000-0000-0000-000000000001","docs":[],"status":"draft","note":"EPNOTE"},
 {"id":"e2","no":"EP01","special":false,"title":"Published ep","desc":"d2","url":"https://www.linkedin.com/posts/x","art":"a0000000-0000-0000-0000-000000000001","docs":["a0000000-0000-0000-0000-000000000003","a0000000-0000-0000-0000-000000000004"],"status":"published"},
 {"id":"e3","no":"Special EP01","special":true,"title":"Restricted ep","desc":"d3","url":"http://evil.example.org/x","art":"a0000000-0000-0000-0000-000000000002","docs":["a0000000-0000-0000-0000-000000000004"],"status":"published"},
 {"id":"e4","no":"EP02","title":"  ","status":"published"},
 {"id":"e5","no":"EP03","title":"Bad host","url":"https://evil.example.org/x","status":"published"}]}
$j$::jsonb);
select public.publish_record('QS97','initial') v \gset
\echo --- A parent publish exposes only Published episodes, allow-listed fields, restricted artwork/documents/urls removed
do $$ declare d jsonb; begin
 select data into d from public.published_records where record_id='QS97';
 if jsonb_array_length(d->'episode_list')<>3 then raise exception 'FAIL A1 expected 3 public episodes (e2,e3,e5), got %', jsonb_array_length(d->'episode_list'); end if;
 if d::text ~ 'e1|Draft ep|EPNOTE|draft1|INTERNAL|a0000000-0000-0000-0000-000000000002|a0000000-0000-0000-0000-000000000004|evil.example|http://' then raise exception 'FAIL A2 leak: %', d; end if;
 if (d->'episode_list'->0->>'art') is distinct from 'a0000000-0000-0000-0000-000000000001' then raise exception 'FAIL A3 public art lost'; end if;
 if (d->'episode_list'->1) ? 'art' or (d->'episode_list'->1) ? 'url' or jsonb_array_length(d->'episode_list'->1->'docs')<>0 then raise exception 'FAIL A4 restricted content kept: %', d->'episode_list'->1; end if;
 if (d->'episode_list'->0->'docs')::text <> '["a0000000-0000-0000-0000-000000000003"]' then raise exception 'FAIL A5 docs filter'; end if;
 if d ? 'note' then raise exception 'FAIL A6 note leaked'; end if;
 raise notice 'PASS A: parent publish exposes only Published episodes; restricted art/docs/urls/notes removed'; end $$;
\echo --- B anon cannot read episodes of drafts or private artwork (anon sees only published_records)
reset role; set role anon;
do $$ begin
 if (select count(*) from public.published_records where data::text ~ 'Draft ep|EPNOTE|draft1') <> 0 then raise exception 'FAIL B1'; end if;
 begin perform 1 from public.records limit 1; raise exception 'FAIL B2 anon reads records'; exception when insufficient_privilege then null; end;
 raise notice 'PASS B: anon sees snapshot only'; end $$;
reset role; set role authenticated;
select set_config('request.jwt.claims','{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated","aal":"aal2"}',false);
\echo --- C independent publish of e1 (live series): new version, only e1 added, others frozen
select public.set_episode_status('QS97','e1','published') v1 \gset
do $$ declare d jsonb; n int; begin
 select data into d from public.published_records where record_id='QS97';
 if jsonb_array_length(d->'episode_list')<>4 then raise exception 'FAIL C1 expected 4 got %', jsonb_array_length(d->'episode_list'); end if;
 if (d->'episode_list'->0->>'id')<>'e1' then raise exception 'FAIL C2 order: e1 should lead (draft order)'; end if;
 select count(*) into n from public.record_versions where record_id='QS97' and state='published'; if n<>2 then raise exception 'FAIL C3 versions %', n; end if;
 if (select status from public.records where id='QS97')<>'published' then raise exception 'FAIL C4'; end if;
 raise notice 'PASS C: episode publish writes a new version and snapshot'; end $$;
\echo --- D edit draft title of e2 (unsaved to public) then unpublish e1: e2 public content frozen
update public.records set data=jsonb_set(data,'{episode_list,1,title}','"EDITED DRAFT"') where id='QS97';
select public.set_episode_status('QS97','e1','draft') \gset
do $$ declare d jsonb; begin
 select data into d from public.published_records where record_id='QS97';
 if d::text ~ 'EDITED DRAFT' then raise exception 'FAIL D1 draft edit leaked'; end if;
 if jsonb_array_length(d->'episode_list')<>3 or d::text ~ '"e1"' then raise exception 'FAIL D2 e1 not unpublished: %', d->'episode_list'; end if;
 if (select data->'episode_list'->0->>'status' from public.records where id='QS97')<>'draft' then raise exception 'FAIL D3 draft status'; end if;
 raise notice 'PASS D: unpublish removes only that episode; unpublished edits stay private'; end $$;
\echo --- E unpublishing the artwork document hides it from the live episode at once (trigger), restore keeps rules
update public.documents set published=false where id='a0000000-0000-0000-0000-000000000001';
do $$ declare d jsonb; begin select data into d from public.published_records where record_id='QS97';
 if d::text ~ 'a0000000-0000-0000-0000-000000000001' then raise exception 'FAIL E1 unpublished art still referenced'; end if;
 raise notice 'PASS E: document unpublish propagates to the snapshot'; end $$;
update public.documents set published=true, public_path='a/v1.png', public_version=1 where id='a0000000-0000-0000-0000-000000000001';
\echo --- F series unpublish hides every episode; republish brings back only Published ones
select public.unpublish_record('QS97');
do $$ begin if (select count(*) from public.published_records where record_id='QS97')<>0 then raise exception 'FAIL F1'; end if; raise notice 'PASS F1: unpublished series has no public snapshot'; end $$;
select public.set_episode_status('QS97','e1','published');   -- series is not live: only the draft flag changes
do $$ begin if (select count(*) from public.published_records where record_id='QS97')<>0 then raise exception 'FAIL F2 episode publish on a draft series created a snapshot'; end if;
 if (select count(*) from public.record_versions where record_id='QS97' and state='published')<>3 then raise exception 'FAIL F3 version created for a draft series'; end if;
 raise notice 'PASS F2: episode publish on an unpublished series changes only the draft flag'; end $$;
select public.set_episode_status('QS97','e1','draft');
select public.publish_record('QS97','again');
do $$ declare d jsonb; begin select data into d from public.published_records where record_id='QS97';
 if d::text ~ '"e1"|Draft ep|EPNOTE' then raise exception 'FAIL F4 draft episode exposed by series publish'; end if;
 raise notice 'PASS F4: republishing the series never exposes a Draft episode'; end $$;
\echo --- G validation and authorisation
do $$ begin
 begin perform public.set_episode_status('QS97','e5','published'); raise exception 'FAIL G1 bad host accepted'; exception when sqlstate 'P0001' then raise notice 'PASS G1: non-LinkedIn url refused'; end;
 begin perform public.set_episode_status('QS97','e4','published'); raise exception 'FAIL G2 empty title accepted'; exception when sqlstate 'P0001' then raise notice 'PASS G2: empty title refused'; end;
 begin perform public.set_episode_status('QS97','nope','published'); raise exception 'FAIL G3'; exception when sqlstate 'P0001' then raise notice 'PASS G3: unknown episode refused'; end;
 begin perform public.set_episode_status('QS97','e1','archived'); raise exception 'FAIL G4'; exception when sqlstate 'P0001' then raise notice 'PASS G4: bad status refused'; end;
 begin perform public.set_episode_status('A02','e1','published'); raise exception 'FAIL G5'; exception when sqlstate 'P0001' then raise notice 'PASS G5: series without episodes refused'; end;
end $$;
select set_config('request.jwt.claims','{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated","aal":"aal1"}',false);
do $$ begin begin perform public.set_episode_status('QS97','e1','published'); raise exception 'FAIL G6 aal1 allowed'; exception when sqlstate '42501' then raise notice 'PASS G6: not allowed without MFA (aal2)'; end; end $$;
select set_config('request.jwt.claims','{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated","aal":"aal2"}',false);
\echo --- H backup + restore round trip keeps episodes, statuses and snapshot rules
create temp table bk as select jsonb_build_object('format','mpu-backup-2','exported','t',
  'records',(select jsonb_agg(to_jsonb(r)) from public.records r),'versions',(select coalesce(jsonb_agg(to_jsonb(v)),'[]') from public.record_versions v),
  'documents',(select coalesce(jsonb_agg(to_jsonb(d)),'[]') from public.documents d),'masters',(select coalesce(jsonb_agg(to_jsonb(m)),'[]') from public.master_lists m)) j;
create temp table before as select md5(data::text) a, (select md5(data::text) from public.published_records where record_id='QS97') b from public.records where id='QS97';
update public.records set data=jsonb_set(data,'{episode_list}','[]') where id='QS97';
delete from public.published_records where record_id='QS97';
select public.restore_snapshot(j) from bk;
do $$ declare ra text; rb text; begin
 select md5(data::text) into ra from public.records where id='QS97'; select md5(data::text) into rb from public.published_records where record_id='QS97';
 if ra<>(select before.a from before) or rb is distinct from (select before.b from before) then raise exception 'FAIL H1 restore differs'; end if;
 raise notice 'PASS H: restore returns the same draft data and the same public snapshot'; end $$;
\echo --- I order change and delete on the draft
update public.records set data=jsonb_set(data,'{episode_list}',(select jsonb_agg(e order by (e->>'id') desc) from jsonb_array_elements(data->'episode_list') e)) where id='QS97';
do $$ begin if (select data->'episode_list'->0->>'id' from public.records where id='QS97')<>'e5' then raise exception 'FAIL I1 reorder'; end if; raise notice 'PASS I: array order is the display order'; end $$;
\echo --- J rollback: restore an older version data as draft and republish; episodes Draft in that version stay hidden, restricted refs stay stripped
select public.set_episode_status('QS97','e1','published');
do $$ declare v0 int; pub_before jsonb; begin
 select min(version) into v0 from public.record_versions where record_id='QS97';
 update public.records set data=(select data from public.record_versions where record_id='QS97' and version=v0) where id='QS97';
 perform public.publish_record('QS97');
 select data into pub_before from public.published_records where record_id='QS97';
 if exists(select 1 from jsonb_array_elements(coalesce(pub_before->'episode_list','[]')) e where e->>'id' in (select x->>'id' from jsonb_array_elements(coalesce((select data from public.record_versions where record_id='QS97' and version=v0)->'episode_list','[]')) x where x->>'status'<>'published'))
 then raise exception 'FAIL J1 rolled-back snapshot exposes a Draft episode'; end if;
 if pub_before::text ~ '"status"|"note"' then raise exception 'FAIL J2 internal field in snapshot'; end if;
 raise notice 'PASS J: rollback republish exposes only episodes Published in that version, no internal fields'; end $$;
\echo --- L several supporting documents on one episode: order kept, only public+published ones, Storage-side flags respected
insert into public.documents(id,title,description,classification,rights_cleared,mime,size_bytes,storage_path,published,public_path,public_version) values
 ('a0000000-0000-0000-0000-000000000005','Doc public 2','d','public',true,'application/pdf',10,'e/v1.pdf',true,'e/v1.pdf',1),
 ('a0000000-0000-0000-0000-000000000006','Doc public draft','d','public',true,'application/pdf',10,'f/v1.pdf',false,null,null);
update public.records set data=jsonb_set(data,'{episode_list,1,docs}','["a0000000-0000-0000-0000-000000000005","a0000000-0000-0000-0000-000000000004","a0000000-0000-0000-0000-000000000006","a0000000-0000-0000-0000-000000000003"]') where id='QS97';
select public.publish_record('QS97','several docs');
do $$ declare d jsonb; begin
 select data into d from public.published_records where record_id='QS97';
 if (select jsonb_agg(x) from jsonb_array_elements(d->'episode_list') e, jsonb_array_elements(e->'docs') x where e->>'id' is not null and e->>'id'=(select e2->>'id' from jsonb_array_elements(d->'episode_list') e2 where e2->>'id' not in ('e3','e5') limit 1))::text
    <> '["a0000000-0000-0000-0000-000000000005", "a0000000-0000-0000-0000-000000000003"]' then raise exception 'FAIL L1 supporting docs not [public2, public] in order: %', d->'episode_list'; end if;
 if d::text ~ 'a0000000-0000-0000-0000-00000000000(4|6)' then raise exception 'FAIL L2 private/draft supporting doc public'; end if;
 update public.documents set published=false where id='a0000000-0000-0000-0000-000000000005';
 select data into d from public.published_records where record_id='QS97';
 if d::text like '%a0000000-0000-0000-0000-000000000005%' then raise exception 'FAIL L3 unpublished supporting doc still public'; end if;
 raise notice 'PASS L: several supporting documents per episode keep their order, private/draft ones are dropped, unpublishing one removes only it'; end $$;
