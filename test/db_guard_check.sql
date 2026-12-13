\set ON_ERROR_STOP 0
insert into auth.users(id,email) values ('11111111-1111-1111-1111-111111111111','qa@x');
insert into public.admin_users(user_id,role) values ('11111111-1111-1111-1111-111111111111','owner');
grant usage on schema public, private to authenticated, anon;
grant all on all tables in schema public to authenticated; grant all on all sequences in schema public to authenticated;
grant execute on all functions in schema public to authenticated; grant execute on all functions in schema private to authenticated;
grant all on storage.objects to authenticated;
select set_config('request.jwt.claims','{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated","aal":"aal2"}',false);
set role authenticated;
insert into public.records(id,kind,slug,status,data) values ('QA90','project','qa-90','draft','{"title":"T","overview":"v1"}');
select public.publish_record('QA90','x');
insert into public.documents(id,title,classification,rights_cleared,mime,size_bytes,storage_path,published,public_path,public_version) values ('22222222-2222-2222-2222-222222222222','a.png','public',true,'image/png',5,'22222222-2222-2222-2222-222222222222/v1-a.png',true,'22222222-2222-2222-2222-222222222222/v1-a.png',1);
insert into storage.objects(bucket_id,name) values ('docs-public','22222222-2222-2222-2222-222222222222/v1-a.png');
create temp table bk as select jsonb_build_object('format','mpu-backup-2','exported','t',
 'records',(select jsonb_agg(to_jsonb(x)) from (select id,kind,slug,status,current_version,published_version,data,image_slot from public.records) x),
 'versions',(select jsonb_agg(to_jsonb(x)) from (select record_id,version,data,state,note,created_at from public.record_versions) x),
 'masters',(select coalesce(jsonb_agg(to_jsonb(x)),'[]') from (select * from public.master_lists) x),'documents','[]'::jsonb) p;
\echo --- 1 restore with no documents while public file exists: must be REFUSED
select public.restore_snapshot(p) from bk;
select count(*) docs_still_published from public.documents where published;
\echo --- 2 revoke the public object first, then restore: must succeed
delete from storage.objects where bucket_id='docs-public';
select public.restore_snapshot(p) from bk;
select count(*) docs from public.documents;
\echo --- 3 restore whose backup keeps the doc published with the same path: allowed with public object present
insert into storage.objects(bucket_id,name) values ('docs-public','33333333-3333-3333-3333-333333333333/v1-b.png');
select public.restore_snapshot(jsonb_set(p,'{documents}','[{"id":"33333333-3333-3333-3333-333333333333","title":"b.png","classification":"public","rights_cleared":true,"mime":"image/png","size_bytes":5,"storage_path":"33333333-3333-3333-3333-333333333333/v1-b.png","published":true,"public_path":"33333333-3333-3333-3333-333333333333/v1-b.png","public_version":1,"current_version":1}]')) from bk;
select count(*) published_docs from public.documents where published;
select count(*) pubrec from public.published_records;
