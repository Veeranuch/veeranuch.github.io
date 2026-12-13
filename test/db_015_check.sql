\set ON_ERROR_STOP 0
insert into auth.users(id,email) values ('11111111-1111-1111-1111-111111111111','qa@x');
insert into public.admin_users(user_id,role) values ('11111111-1111-1111-1111-111111111111','owner');
grant usage on schema public, private to authenticated, anon;
grant all on all tables in schema public to authenticated; grant all on all sequences in schema public to authenticated;
grant execute on all functions in schema public to authenticated; grant execute on all functions in schema private to authenticated;
grant all on storage.objects to authenticated; grant select on public.published_records, public.published_documents to anon;
select set_config('request.jwt.claims','{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated","aal":"aal2"}',false);
set role authenticated;
insert into public.documents(id,title,description,classification,rights_cleared,mime,size_bytes,storage_path,published,public_path,public_version) values
 ('22222222-2222-2222-2222-222222222222','Charter','ok','public',true,'application/pdf',10,'a/v1.pdf',true,'a/v1.pdf',1),
 ('33333333-3333-3333-3333-333333333333','Secret draft','private words','private',false,'application/pdf',10,'b/v1.pdf',false,null,null),
 ('44444444-4444-4444-4444-444444444444','Draft public','x','public',true,'application/pdf',10,'c/v1.pdf',false,null,null);
insert into public.documents(id,title,description,classification,rights_cleared,mime,size_bytes,storage_path,external_url,published) values
 ('55555555-5555-5555-5555-555555555555','PMO Dashboard','hosted','public',true,'text/uri-list',1,'link:55555555','https://example.org/pmo',true),
 ('66666666-6666-6666-6666-666666666666','Secret site','conf','confidential',false,'text/uri-list',1,'link:66666666','https://secret.example.org/x',false);
\echo --- bad url rejected (expect error)
insert into public.documents(id,title,classification,mime,size_bytes,storage_path,external_url) values ('77777777-7777-7777-7777-777777777777','bad','public','text/uri-list',1,'l','javascript:alert(1)');
insert into public.documents(id,title,classification,mime,size_bytes,storage_path,external_url) values ('77777777-7777-7777-7777-777777777777','bad','public','text/uri-list',1,'l','http://plain.example.org');
\echo --- publish rules: published private link rejected (expect error)
update public.documents set published=true where id='66666666-6666-6666-6666-666666666666';
insert into public.records(id,kind,slug,status,data) values ('QA95','project','qa-95','draft','{"title":"T","image":"33333333-3333-3333-3333-333333333333","docs":["22222222-2222-2222-2222-222222222222","33333333-3333-3333-3333-333333333333","44444444-4444-4444-4444-444444444444"],"phases":[{"id":"p1","name":"Init","docs":["22222222-2222-2222-2222-222222222222","55555555-5555-5555-5555-555555555555","66666666-6666-6666-6666-666666666666"]},{"id":"p2","name":"Hidden","docs":["33333333-3333-3333-3333-333333333333"]}]}');
insert into public.records(id,kind,slug,status,data) values ('QA96','series','qa-96','draft',('{"title":"S","docs":["33333333-3333-3333-3333-333333333333"],"episodes":"Ep1 | https://l.example/1 | doc:22222222-2222-2222-2222-222222222222\nEp2 | https://l.example/2 | doc:33333333-3333-3333-3333-333333333333\nEp3 | https://l.example/3"}')::jsonb);
select public.publish_record('QA95','x'); select public.publish_record('QA96','x');
\echo --- 1 initial publish: public data (expect docs=[2222], phases=[p1:[2222,5555]], no image, no 3333/4444/6666)
select data->'docs' docs, data->'phases' phases, data ? 'image' has_image from public.published_records where record_id='QA95';
select data->>'episodes' eps, data->'docs' docs from public.published_records where record_id='QA96';
select (data::text ~ '3333|4444|6666|Secret') leak from public.published_records;
\echo --- 2 publish doc 4444 -> appears; unpublish 2222 -> removed everywhere
update public.documents set published=true, public_path='c/v1.pdf', public_version=1 where id='44444444-4444-4444-4444-444444444444';
select data->'docs' from public.published_records where record_id='QA95';
update public.documents set published=false where id='22222222-2222-2222-2222-222222222222';
select data->'docs' docs, data->'phases' ph from public.published_records where record_id='QA95';
select data->>'episodes' from public.published_records where record_id='QA96';
\echo --- 3 reclassify link to private (published must be reset first -> trigger path)
update public.documents set published=false where id='55555555-5555-5555-5555-555555555555';
select data->'phases' from public.published_records where record_id='QA95';
\echo --- 4 owner keeps complete private refs
select data->'docs' from public.records where id='QA95';
\echo --- 5 anon view exposes only public links
select id,title,external_url from public.published_documents order by id;
\echo --- 6 restore round trip does not reintroduce
update public.documents set published=true, public_path='a/v1.pdf', public_version=1 where id='22222222-2222-2222-2222-222222222222';
update public.documents set published=true where id='55555555-5555-5555-5555-555555555555';
create temp table bk as select jsonb_build_object('format','mpu-backup-2','exported','t',
 'records',(select jsonb_agg(to_jsonb(r)) from public.records r),'documents',(select jsonb_agg(to_jsonb(d)) from public.documents d),
 'versions',(select coalesce(jsonb_agg(to_jsonb(v)),'[]') from public.record_versions v),'masters',(select coalesce(jsonb_agg(to_jsonb(m)),'[]') from public.master_lists m)) p;
delete from storage.objects where bucket_id='docs-public';
insert into storage.objects(bucket_id,name) values ('docs-public','a/v1.pdf'),('docs-public','c/v1.pdf');
select public.restore_snapshot(p) from bk;
select data->'phases' ph, data->'docs' docs from public.published_records where record_id='QA95';
select (data::text ~ '3333|6666|Secret') leak from public.published_records;
select external_url from public.documents where id='55555555-5555-5555-5555-555555555555';
