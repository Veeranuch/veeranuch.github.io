import subprocess,sys,json,re,threading,time
DB=sys.argv[1];P=lambda sql:subprocess.run(['/usr/lib/postgresql/16/bin/psql','-h','/tmp/pg15','-p','5545','-U','postgres','-q','-At','-d',DB,'-c',sql],capture_output=True,text=True,user='postgres')
HDR="set role authenticated; select set_config('request.jwt.claims','{\"sub\":\"11111111-1111-1111-1111-111111111111\",\"role\":\"authenticated\",\"aal\":\"aal2\"}',false);"
def sess(stmts,sleep,out):
    sql=HDR+'begin;'+stmts+f'select pg_sleep({sleep});commit;'
    r=P(sql);out.append(r.stderr)
def U(n):return "update public.documents set published=false where id='aaaaaaaa-0000-0000-0000-00000000000%d';"%n
def Pb(n):return "update public.documents set published=true,classification='public',rights_cleared=true where id='aaaaaaaa-0000-0000-0000-00000000000%d';"%n
def run(label,jobs):
    P("update public.documents set published=true,classification='public',rights_cleared=true;select 1")
    P("update public.published_records pr set data=private.public_data(pr.kind,v.data) from public.records r join public.record_versions v on v.record_id=r.id and v.version=r.published_version and v.state='published' where pr.record_id=r.id")
    outs=[];ts=[threading.Thread(target=sess,args=(s,sl,outs)) for s,sl in jobs]
    [t.start() or time.sleep(0.3) for t in ts];[t.join() for t in ts]
    # expected from the truth table
    pub=P("select string_agg(id::text,',') from public.documents where published and classification='public' and rights_cleared").stdout.strip().split(',')
    snap=P("select string_agg(data::text,' ') from public.published_records").stdout
    leaked=[i for i in re.findall(r'aaaaaaaa-0000-0000-0000-00000000000\d',snap) if i not in pub]
    # lost: public docs referenced by the owner record must be in the snapshot
    lost=[i for i in pub if i and i not in snap]
    dl=any('deadlock' in o for o in outs);errs=[o for o in outs if o.strip()]
    owner=P("select data::text from public.records where id='QC01'").stdout
    ok=not leaked and not lost and not dl and owner.count('aaaaaaaa')==8
    print(('PASS' if ok else 'FAIL'),label,{'restricted_leaked':sorted(set(leaked)),'lost_updates':lost,'deadlock':dl,'errors':[e[:80] for e in errs]});return ok
res=[]
res.append(run('3 concurrent unpublications (2 PDFs + 1 link)',[(U(1),2),(U(2),2),(U(3),2)]))
res.append(run('3 concurrent unpublications repeated, other order',[(U(3),2),(U(1),2),(U(2),2)]))
res.append(run('unpublish + publish mix: 4 unpublished then 1 & 3 republished concurrently with 2 unpublish',[(U(4),1.5),(U(1),1.5)]))
P("update public.documents set published=false where id in ('aaaaaaaa-0000-0000-0000-000000000002','aaaaaaaa-0000-0000-0000-000000000003')")
res.append(run('concurrent republish of two docs while a third is unpublished',[(Pb(2),2),(Pb(3),2),(U(4),2)]))
res.append(run('same document unpublished by two sessions',[(U(1),2),(U(1),2),(U(2),2)]))
PUB="select public.publish_record('QC01','c');select public.publish_record('QC02','c');"
res.append(run('publish_record (both records) concurrent with two unpublications',[(PUB,1.5),(U(1),1.5),(U(3),1.5)]))
res.append(run('three unpublications concurrent with a project publish, other order',[(U(2),1.5),(PUB,1.5),(U(4),1.5)]))
for i in range(3):res.append(run('repeat %d: 3 concurrent unpublications'%(i+1),[(U(1),1),(U(2),1),(U(3),1)]))
# backup / restore after concurrent changes
P("update public.documents set published=true,classification='public',rights_cleared=true")
P("update public.published_records pr set data=private.public_data(pr.kind,v.data) from public.records r join public.record_versions v on v.record_id=r.id and v.version=r.published_version and v.state='published' where pr.record_id=r.id")
outs=[];ts=[threading.Thread(target=sess,args=(s_,1.5,outs)) for s_ in (U(1),U(2),U(3))];[t.start() or time.sleep(0.2) for t in ts];[t.join() for t in ts]
bk=P("select jsonb_build_object('format','mpu-backup-2','exported','t','records',(select jsonb_agg(to_jsonb(r)) from public.records r),'documents',(select jsonb_agg(to_jsonb(d)) from public.documents d),'versions',(select coalesce(jsonb_agg(to_jsonb(v)),'[]') from public.record_versions v),'masters',(select coalesce(jsonb_agg(to_jsonb(m)),'[]') from public.master_lists m))").stdout.strip().replace("'","''")
r=P(HDR+"select public.restore_snapshot('"+bk+"'::jsonb);")
snap=P("select string_agg(data::text,' ') from public.published_records").stdout
pub=P("select string_agg(id::text,',') from public.documents where published and classification='public' and rights_cleared").stdout.strip().split(',')
leak=[i for i in re.findall(r'aaaaaaaa-0000-0000-0000-00000000000\d',snap) if i not in pub]
ok=not leak and 'deadlock' not in r.stderr and r.returncode==0 and P("select data::text from public.records where id='QC01'").stdout.count('aaaaaaaa')==8
print(('PASS' if ok else 'FAIL'),'backup/restore after concurrent unpublications: no restricted refs reintroduced, owner references intact',leak,r.stderr[:100]);res.append(ok)
sys.exit(0 if all(res) else 1)
