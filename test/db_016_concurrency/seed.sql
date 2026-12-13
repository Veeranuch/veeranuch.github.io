insert into auth.users(id,email) values ('11111111-1111-1111-1111-111111111111','qa@x') on conflict do nothing;
insert into public.admin_users(user_id,role) values ('11111111-1111-1111-1111-111111111111','owner') on conflict do nothing;
grant usage on schema public, private to authenticated, anon; grant all on all tables in schema public to authenticated; grant execute on all functions in schema public to authenticated;
set role authenticated; select set_config('request.jwt.claims','{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated","aal":"aal2"}',false);
insert into public.documents(id,title,description,classification,rights_cleared,mime,size_bytes,storage_path,published,public_path,public_version) values
 ('aaaaaaaa-0000-0000-0000-000000000001','Pdf One','d1','public',true,'application/pdf',9,'a/1.pdf',true,'a/1.pdf',1),
 ('aaaaaaaa-0000-0000-0000-000000000002','Pdf Two','d2','public',true,'application/pdf',9,'a/2.pdf',true,'a/2.pdf',1),
 ('aaaaaaaa-0000-0000-0000-000000000004','Pdf Four','d4','public',true,'application/pdf',9,'a/4.pdf',true,'a/4.pdf',1);
insert into public.documents(id,title,classification,rights_cleared,mime,size_bytes,storage_path,external_url,published) values
 ('aaaaaaaa-0000-0000-0000-000000000003','Link Three','public',true,'text/uri-list',1,'link:3','https://example.org/three',true);
insert into public.records(id,kind,slug,status,data) values
 ('QC01','project','qc-1','draft','{"title":"P","docs":["aaaaaaaa-0000-0000-0000-000000000001","aaaaaaaa-0000-0000-0000-000000000002","aaaaaaaa-0000-0000-0000-000000000003","aaaaaaaa-0000-0000-0000-000000000004"],"phases":[{"id":"a","name":"A","docs":["aaaaaaaa-0000-0000-0000-000000000001","aaaaaaaa-0000-0000-0000-000000000003"]},{"id":"b","name":"B","docs":["aaaaaaaa-0000-0000-0000-000000000002","aaaaaaaa-0000-0000-0000-000000000004"]}]}'),
 ('QC02','series','qc-2','draft','{"title":"S","docs":["aaaaaaaa-0000-0000-0000-000000000001","aaaaaaaa-0000-0000-0000-000000000002"],"episodes":"E1 | https://l/1 | doc:aaaaaaaa-0000-0000-0000-000000000001\nE2 | https://l/2 | doc:aaaaaaaa-0000-0000-0000-000000000002\nE3 | https://l/3 | doc:aaaaaaaa-0000-0000-0000-000000000003"}');
select public.publish_record('QC01','x'); select public.publish_record('QC02','x');
