\set ON_ERROR_STOP 0
insert into auth.users(id,email) values ('11111111-1111-1111-1111-111111111111','qa@x');
insert into public.admin_users(user_id,role) values ('11111111-1111-1111-1111-111111111111','owner');
grant usage on schema public, private to authenticated, anon;
grant all on all tables in schema public to authenticated; grant all on all sequences in schema public to authenticated;
grant execute on all functions in schema public to authenticated; grant execute on all functions in schema private to authenticated;
grant all on storage.objects to authenticated; grant select on public.published_records, public.published_documents to anon;
select set_config('request.jwt.claims','{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated","aal":"aal2"}',false);
set role authenticated;
\echo --- A column + whitelist
select count(*) whitelist_phases from public.public_field_whitelist where kind='project' and field='phases';
insert into public.documents(id,title,description,classification,rights_cleared,mime,size_bytes,storage_path,published,public_path,public_version) values
 ('22222222-2222-2222-2222-222222222222','Charter','Signed charter','public',true,'application/pdf',10,'22222222-2222-2222-2222-222222222222/v1-a.pdf',true,'22222222-2222-2222-2222-222222222222/v1-a.pdf',1),
 ('33333333-3333-3333-3333-333333333333','Secret draft','private words','private',false,'application/pdf',10,'33333333-3333-3333-3333-333333333333/v1-b.pdf',false,null,null);
insert into storage.objects(bucket_id,name) values ('docs-public','22222222-2222-2222-2222-222222222222/v1-a.pdf');
insert into public.records(id,kind,slug,status,data) values ('QA90','project','qa-90','draft','{"title":"T","overview":"v","phases":[{"id":"ph1","name":"Initiate","docs":["22222222-2222-2222-2222-222222222222","33333333-3333-3333-3333-333333333333"]}],"note":"internal"}');
select public.publish_record('QA90','x');
\echo --- B published snapshot carries phases, not the internal note
select data->'phases'->0->>'name' phase, data ? 'note' has_note from public.published_records where record_id='QA90';
\echo --- C anon sees published document description only
reset role; set role anon;
select title, description from public.published_documents order by title;
select count(*) anon_draft_desc from public.documents where description='private words';
reset role; set role authenticated;
select set_config('request.jwt.claims','{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated","aal":"aal2"}',false);
\echo --- D backup / restore round trip keeps description and phases
create temp table bk as select jsonb_build_object('format','mpu-backup-2','exported','t',
 'records',(select jsonb_agg(to_jsonb(x)) from (select id,kind,slug,status,current_version,published_version,data,image_slot from public.records) x),
 'versions',(select jsonb_agg(to_jsonb(x)) from (select record_id,version,data,state,note,created_at from public.record_versions) x),
 'masters',(select coalesce(jsonb_agg(to_jsonb(x)),'[]') from (select * from public.master_lists) x),
 'documents',(select jsonb_agg(to_jsonb(x)) from (select id,title,description,classification,rights_note,rights_cleared,mime,size_bytes,sha256,storage_path,current_version,published,public_path,public_version,sanitized,created_at from public.documents) x)) p;
update public.documents set description='changed';
update public.records set data=jsonb_set(data,'{phases}','[]') where id='QA90';
select public.restore_snapshot(p) from bk;
select title,description,published from public.documents order by title;
select data->'phases'->0->>'name' phase_after from public.records where id='QA90';
select data->'phases'->0->>'name' public_phase_after from public.published_records where record_id='QA90';
\echo --- E description length check
update public.documents set description=repeat('x',601) where title='Charter';
