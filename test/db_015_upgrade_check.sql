insert into auth.users(id,email) values ('11111111-1111-1111-1111-111111111111','qa@x');
insert into public.admin_users(user_id,role) values ('11111111-1111-1111-1111-111111111111','owner');
grant usage on schema public, private to authenticated, anon; grant all on all tables in schema public to authenticated;grant execute on all functions in schema public to authenticated;
select set_config('request.jwt.claims','{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated","aal":"aal2"}',false);
set role authenticated;
insert into public.documents(id,title,classification,mime,size_bytes,storage_path) values ('33333333-3333-3333-3333-333333333333','Secret','private','application/pdf',1,'x');
insert into public.records(id,kind,slug,status,data) values ('QA91','project','qa-91','draft','{"title":"T","docs":["33333333-3333-3333-3333-333333333333"],"phases":[{"id":"a","name":"A","docs":["33333333-3333-3333-3333-333333333333"]}]}');
select public.publish_record('QA91','x');
select data from public.published_records where record_id='QA91';
