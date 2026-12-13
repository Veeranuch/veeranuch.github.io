"""Contract mock of the Supabase endpoints the MPU client uses (GoTrue + PostgREST subset). NOT Supabase: it only lets the
browser flow be exercised offline. TOTP code accepted: 123456. Password: correct-horse. Data = migration 003 rows."""
import json,re,time,base64,threading,http.server,socketserver,functools,urllib.parse,os,sys
SQL=open(os.environ.get('MPU_BASELINE_SQL') or (sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','migrations','003_load_master_data_drafts.sql')),encoding='utf-8').read()
ROWS=[]
for m in re.finditer(r"values \('([A-Z0-9]+)','(\w+)','([^']+)','draft',null,\$j\$(.*?)\$j\$::jsonb",SQL):
    ROWS.append(dict(id=m.group(1),kind=m.group(2),slug=m.group(3),status='draft',current_version=0,published_version=None,data=json.loads(m.group(4)),image_slot=None,created_at='2026-12-11T00:00:00Z',updated_at='2026-12-11T00:00:00Z'))
assert len(ROWS)==47,len(ROWS)
_p17=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','migrations','017_add_hackathon_record.sql')
if not os.path.exists(_p17):_p17=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','migrations','017_add_hackathon_record.sql')
_p17=os.environ.get('MPU_C02_SQL') or _p17
_m=re.search(r"select '(C02)','(\w+)','([^']+)','draft',null,\$j\$(.*?)\$j\$::jsonb",open(_p17,encoding='utf-8').read())
ROWS.append(dict(ROWS[0],id=_m.group(1),kind=_m.group(2),slug=_m.group(3),data=json.loads(_m.group(4))))
assert len(ROWS)==48,len(ROWS)
ST=dict(documents={},storage={'docs-private':{},'docs-public':{}},records={r['id']:r for r in ROWS},published={},versions=[],audit=[],factors={},masters=[],log=[])
import re as _re
_p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','migrations','002_seed_whitelist_and_lists.sql')
if not os.path.exists(_p):_p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','migrations','002_seed_whitelist_and_lists.sql')
for _l,_v,_t,_i in _re.findall(r"\('(industry|project_type)','([^']+)','([^']+)',(\d+)\)",open(_p).read()):ST['masters'].append(dict(list_name=_l,value=_v,label=_t,sort=int(_i),active=True))
UID='e939438d-c4e7-44bd-98a8-b1448976a45c'
def b64(d):return base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip('=')
def jwt(aal):return b64({'alg':'HS256'})+'.'+b64({'sub':UID,'aal':aal,'exp':int(time.time())+3600,'role':'authenticated'})+'.sig'
def claims(tok):
    try:
        p=tok.split('.')[1];p+='='*(-len(p)%4);return json.loads(base64.urlsafe_b64decode(p))
    except Exception:return {}
def now():return time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
WL=lambda r:{k:v for k,v in r['data'].items() if k not in('note','source','verified')}
def okdoc(i):
    d=ST['documents'].get(i) if isinstance(i,str) else None
    return bool(d and d['published'] and d['classification']=='public' and d['rights_cleared'])
def strip_ep(l):
    p=[x.strip() for x in l.split('|')]
    return ' | '.join(x for n,x in enumerate(p) if n==0 or not x.lower().startswith('doc:') or okdoc(x[4:].strip()))
def PD(r):
    # mirrors private.public_data() of migration 015 on the stored published version
    v=next((x for x in ST['versions'] if x['record_id']==r['id'] and x['state']=='published' and x['version']==r.get('published_version')),None)
    d=dict(WL(dict(r,data=(v['data'] if v else r['data']))))
    if 'docs' in d:d['docs']=[x for x in d['docs'] if okdoc(x)] if isinstance(d['docs'],list) else None
    if d.get('image') is not None and not okdoc(d.get('image')):d.pop('image')
    if 'phases' in d:
        d['phases']=[{k:v for k,v in dict(id=p.get('id'),name=p.get('name'),desc=(p.get('desc') or None),docs=[x for x in (p.get('docs') or []) if okdoc(x)]).items() if v is not None} for p in d['phases'] if isinstance(p,dict)] if isinstance(d['phases'],list) else []
        d['phases']=[p for p in d['phases'] if p['docs']]
    if 'episode_list' in d:
        import re as _r
        ok=lambda u:bool(_r.match(r'^https://(www\.)?(linkedin\.com|lnkd\.in)(/[^\s]*)?$',u or '',_r.I))
        L=d['episode_list'] if isinstance(d['episode_list'],list) else []
        d['episode_list']=[{k:v for k,v in dict(id=e.get('id'),no=e.get('no'),special=e.get('special') is True,title=e.get('title'),desc=e.get('desc') or None,
            url=e.get('url') if ok(e.get('url')) else None,art=e.get('art') if okdoc(e.get('art')) else None,
            docs=[x for x in (e.get('docs') or []) if isinstance(x,str) and okdoc(x)]).items() if v is not None} for e in L
            if isinstance(e,dict) and e.get('status')=='published' and e.get('id') and str(e.get('title') or '').strip()]
    if isinstance(d.get('episodes'),str):d['episodes']='\n'.join(strip_ep(l) for l in __import__('re').split(r'\r?\n',d['episodes']))
    return d
def audit(a,eid,detail=None):ST['audit'].append(dict(id=len(ST['audit'])+1,at=now(),actor=UID,action=a,entity='records',entity_id=eid,detail=detail or {}))
class H(http.server.SimpleHTTPRequestHandler):
    # Python < 3.13 has no built-in MIME type for .mjs; browsers refuse ES modules (PDF.js) served as octet-stream
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript','.js':'text/javascript'}
    def log_message(s,*a):pass
    def send_json(s,code,obj):
        b=b'' if code==204 else json.dumps(obj).encode();s.send_response(code);s.send_header('Content-Type','application/json');s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
    def body(s):
        n=int(s.headers.get('Content-Length') or 0);return json.loads(s.rfile.read(n) or b'null') if n else None
    def claims(s):
        a=s.headers.get('Authorization','');return claims(a[7:]) if a.startswith('Bearer ') else {}
    def admin(s):c=s.claims();return c.get('aal')=='aal2' and c.get('sub')==UID
    def do_GET(s):s.route('GET')
    def do_POST(s):s.route('POST')
    def do_PATCH(s):s.route('PATCH')
    def do_DELETE(s):s.route('DELETE')

    def raw(s):
        n=int(s.headers.get('Content-Length') or 0);return s.rfile.read(n) if n else b''
    def send_bin(s,code,b,ct='application/octet-stream'):
        s.send_response(code);s.send_header('Content-Type',ct);s.send_header('Content-Length',str(len(b)));s.send_header('Access-Control-Allow-Origin','*');s.end_headers();s.wfile.write(b)
    def storage(s,m,p,q):
        ST['log'].append((m,p,''));P=urllib.parse.unquote(p)[len('/storage/v1/object/'):]
        if P.startswith('public/'):
            _,bucket,path=P.split('/',2)
            if bucket!='docs-public' or path not in ST['storage'][bucket]:return s.send_json(404,{'statusCode':'404','message':'Object not found'})
            return s.send_bin(200,ST['storage'][bucket][path][0],ST['storage'][bucket][path][1])
        if s.headers.get('apikey')!=KEY:return s.send_json(401,{'message':'No API key'})
        if not s.admin():return s.send_json(403,{'statusCode':'403','error':'Unauthorized','message':'new row violates row-level security policy'})
        if P.startswith('authenticated/') and m=='GET':
            _,bucket,path=P.split('/',2);o=ST['storage'][bucket].get(path)
            return s.send_bin(200,o[0],o[1]) if o else s.send_json(404,{'statusCode':'404','message':'Object not found'})
        if P=='copy' and m=='POST':
            b=s.body();o=ST['storage'][b['bucketId']].get(b['sourceKey'])
            if not o:return s.send_json(404,{'message':'Object not found'})
            if b['destinationKey'] in ST['storage'][b['destinationBucket']]:return s.send_json(409,{'message':'The resource already exists'})
            ST['storage'][b['destinationBucket']][b['destinationKey']]=o;return s.send_json(200,{'Key':b['destinationKey']})
        if P.startswith('list/') and m=='POST':
            bucket=P[5:];b=s.body();pre=b.get('prefix','');out={};
            for k in ST['storage'][bucket]:
                if pre and not k.startswith(pre.rstrip('/')+'/'):continue
                rest=k[len(pre.rstrip('/')+'/'):] if pre else k
                if '/' in rest:out[rest.split('/')[0]]=dict(name=rest.split('/')[0],id=None)
                else:out[rest]=dict(name=rest,id='x')
            return s.send_json(200,list(out.values())[b.get('offset',0):b.get('offset',0)+b.get('limit',100)])
        if m=='DELETE' and P=='docs-public' and ST.get('fail_pub_del'):return s.send_json(500,{'message':'storage unavailable'})
        if m=='DELETE' and P=='docs-private' and ST.get('fail_priv_del'):return s.send_json(500,{'message':'storage unavailable'})
        if m=='DELETE' and '/' not in P:
            for k in s.body()['prefixes']:ST['storage'][P].pop(k,None)
            return s.send_json(200,[])
        if m=='POST':
            bucket,path=P.split('/',1)
            if (s.headers.get('Content-Type') or '') not in ('application/pdf','image/png','image/jpeg','image/webp'):return s.send_json(415,{'statusCode':'415','error':'invalid_mime_type','message':'mime type '+str(s.headers.get('Content-Type'))+' is not supported'})
            ST['storage'][bucket][path]=(s.raw(),s.headers.get('Content-Type'))
            if s.headers.get('x-upsert')!='true' and False:pass
            return s.send_json(200,{'Key':P})
        s.send_json(404,{'message':'mock storage: unhandled '+m+' '+p})
    def route(s,m):
        u=urllib.parse.urlparse(s.path);q=urllib.parse.parse_qs(u.query);p=u.path
        if p.startswith('/storage/'):return s.storage(m,p,q)
        if not p.startswith(('/auth/','/rest/')):
            if m=='GET':return http.server.SimpleHTTPRequestHandler.do_GET(s)
            s.send_error(404);return
        ST['log'].append((m,p,u.query))
        if s.headers.get('apikey')!=KEY:return s.send_json(401,{'message':'No API key'})
        if p=='/auth/v1/token':
            b=s.body();gt=q.get('grant_type',[''])[0]
            if gt=='password':
                if b['email']=='qa-owner@example.test' and b['password']=='correct-horse':return s.send_json(200,{'access_token':jwt('aal1'),'refresh_token':'r1','user':{'id':UID}})
                return s.send_json(400,{'error_code':'invalid_credentials','msg':'Invalid login credentials'})
            return s.send_json(200,{'access_token':jwt(s.last_aal if hasattr(s,'last_aal') else 'aal2'),'refresh_token':'r2'})
        c=s.claims()
        if p=='/auth/v1/user':
            if not c:return s.send_json(401,{'msg':'bad jwt'})
            return s.send_json(200,{'id':UID,'email':'qa-owner@example.test','factors':list(ST['factors'].values())})
        if p=='/auth/v1/factors' and m=='POST':
            fid='f%d'%(len(ST['factors'])+1);ST['factors'][fid]={'id':fid,'factor_type':'totp','status':'unverified'}
            return s.send_json(200,{'id':fid,'type':'totp','totp':{'qr_code':'data:image/svg+xml;utf-8,<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><rect width="100" height="100" fill="#000"/></svg>','secret':'JBSWY3DPEHPK3PXP','uri':'otpauth://totp/x'}})
        mm=re.match(r'/auth/v1/factors/(\w+)(/challenge|/verify)?$',p)
        if mm:
            fid,sub=mm.groups()
            if m=='DELETE':ST['factors'].pop(fid,None);return s.send_json(200,{'id':fid})
            if sub=='/challenge':return s.send_json(200,{'id':'ch1'})
            if sub=='/verify':
                b=s.body()
                if b.get('code')!='123456' and not os.environ.get('MOCK_ANY'):return s.send_json(400,{'error_code':'mfa_verification_failed','msg':'Invalid TOTP code entered'})
                ST['factors'][fid]['status']='verified';return s.send_json(200,{'access_token':jwt('aal2'),'refresh_token':'r2'})
        if p=='/auth/v1/logout':return s.send_json(204,{})
        # ---- PostgREST ----
        t=p.replace('/rest/v1/','')
        def flt(rows):
            for k,v in q.items():
                if k in('select','order','limit','on_conflict'):continue
                if v[0].startswith('eq.'):
                    val=v[0][3:];rows=[r for r in rows if str(r.get(k))==val]
                elif v[0].startswith('not.in.('):
                    ks=json.loads('['+urllib.parse.unquote(v[0][8:-1])+']');rows=[r for r in rows if r.get(k) not in ks]
            return rows
        if t=='published_documents' and m=='GET':
            return s.send_json(200,[dict(id=d['id'],title=d['title'],mime=d['mime'],size_bytes=d['size_bytes'],storage_path=d['public_path'],version=d['public_version'],sanitized=d['sanitized'],description=d.get('description'),external_url=d.get('external_url')) for d in ST['documents'].values() if d['published'] and d['classification']=='public' and d['rights_cleared']])
        if t=='published_records' and m=='GET':
            rows=[dict(record_id=r['id'],kind=r['kind'],slug=r['slug'],version=r['published_version'],data=PD(r),image_slot=None,published_at=now()) for r in ST['records'].values() if r['status']=='published']
            return s.send_json(200,rows)
        if t=='master_lists' and m=='GET':return s.send_json(200,[x for x in ST['masters'] if x['active'] or s.admin()])
        if not s.admin():
            if m=='GET':return s.send_json(200,[])
            return s.send_json(403,{'code':'42501','message':'new row violates row-level security policy'})
        if t=='admin_users':return s.send_json(200,[{'user_id':UID}])
        if t=='public_field_whitelist':return s.send_json(200,[dict(kind=k,field=f) for k in set(r['kind'] for r in ST['records'].values()) for f in ['title','employer','role','industry','project_type','methodology','overview','lifecycle','deliverables','outcomes','summary','certification','tools','start','end','institution','years','dev_status','implemented','planned','category','participation','dates','results','url','learning','curriculum','toc','episodes','docs','image','phases']])
        if t=='audit_log':return s.send_json(200,sorted(ST['audit'],key=lambda a:-a['id'])[:int(q.get('limit',['200'])[0])])
        if t=='record_versions':return s.send_json(200,[v for v in ST['versions'] if v['state']=='published' or 'state' not in q])
        if t=='documents':
            if m=='GET':return s.send_json(200,list(ST['documents'].values()))
            if m=='POST':
                b=s.body()
                if b.get('external_url') and not str(b['external_url']).startswith('https://'):return s.send_json(400,{'code':'23514','message':'violates check constraint documents_external_https'})
                ST['documents'][b['id']]=dict(dict(published=False,classification='private',rights_cleared=False,current_version=1,rights_note=None,sha256=None,public_path=None,public_version=None,sanitized=False,created_at=now()),**b);return s.send_json(201,{})
            if m=='PATCH':
                b=s.body()
                for d in flt(list(ST['documents'].values())):
                    d.update(b)
                    if d.get('external_url') and not str(d['external_url']).startswith('https://'):return s.send_json(400,{'code':'23514','message':'violates check constraint documents_external_https'})
                    if d['published'] and not(d['classification']=='public' and d['rights_cleared'] and (d['public_path'] or d.get('external_url'))):return s.send_json(400,{'code':'23514','message':'violates check constraint doc_publish_rules'})
                return s.send_json(204,{})
            if m=='DELETE':
                for d in flt(list(ST['documents'].values())):ST['documents'].pop(d['id'])
                return s.send_json(204,{})
        if t=='rpc/restore_snapshot':
            b=s.body()['p']
            if ST.get('fail_rpc'):return s.send_json(400,{'code':'21000','message':'DELETE requires a WHERE clause'})
            if b.get('format')!='mpu-backup-2':return s.send_json(400,{'message':'unsupported backup format'})
            keep={d['public_path'] for d in b['documents'] if d.get('published')}
            bad=[k for k in ST['storage']['docs-public'] if k not in keep]
            if bad:return s.send_json(400,{'code':'P0001','message':'public files must be revoked before the restore can remove their publication: '+', '.join(bad)})
            ST['records']={r['id']:dict(r,created_at=now(),updated_at=now()) for r in b['records']}
            ST['versions']=list(b['versions']);ST['masters']=list(b['masters']);ST['documents']={d['id']:d for d in b['documents']}
            audit('RESTORE','',{'records':len(b['records']),'documents':len(b['documents'])})
            return s.send_json(200,{'records':len(ST['records']),'documents':len(ST['documents'])})
        if t=='records':
            if m=='GET':return s.send_json(200,sorted(flt(list(ST['records'].values())),key=lambda r:r['id']))
            if m=='POST':
                b=s.body()
                if b['id'] in ST['records']:return s.send_json(409,{'code':'23505','message':'duplicate key'})
                ST['records'][b['id']]=dict(b,current_version=0,published_version=None,created_at=now(),updated_at=now());audit('INSERT',b['id'],{'title':b['data'].get('title'),'status':'draft'});return s.send_json(201,{})
            if m=='PATCH':
                for r in flt(list(ST['records'].values())):
                    b=s.body();r.update(b);r['updated_at']=now();audit('UPDATE',r['id'],{'title':r['data'].get('title'),'status':r['status']})
                return s.send_json(204,{})
            if m=='DELETE':
                for r in flt(list(ST['records'].values())):ST['records'].pop(r['id']);audit('DELETE',r['id'],{'title':r['data'].get('title')})
                return s.send_json(204,{})
        if t=='master_lists':
            if m=='POST':
                for x in s.body():
                    ST['masters']=[y for y in ST['masters'] if not(y['list_name']==x['list_name'] and y['value']==x['value'])]+[x]
                return s.send_json(201,{})
            if m=='PATCH':
                b=s.body()
                for y in flt(ST['masters']):y.update(b)
                return s.send_json(204,{})
            if m=='DELETE':
                dele=flt(ST['masters']);ST['masters']=[y for y in ST['masters'] if y not in dele];return s.send_json(204,{})
        if t=='rpc/publish_record':
            b=s.body();r=ST['records'].get(b['p_id'])
            if not r:return s.send_json(400,{'message':'unknown record'})
            if r['kind'] in('course','book'):return s.send_json(400,{'code':'P0001','message':'Course and Book stay Draft until owner decision O-23'})
            v=max([x['version'] for x in ST['versions'] if x['record_id']==r['id'] and x['state']=='published'],default=0)+1
            ST['versions'].append(dict(record_id=r['id'],version=v,note=b.get('p_note'),created_at=now(),data=json.loads(json.dumps(r['data'])),state='published'))
            r['status']='published';r['published_version']=v;r['current_version']=v;audit('PUBLISH',r['id'],{'version':v,'title':r['data'].get('title'),'note':b.get('p_note')});return s.send_json(200,v)
        if t=='rpc/set_episode_status':
            b=s.body();r=ST['records'].get(b['p_series'])
            if not s.admin():return s.send_json(403,{'code':'42501','message':'not authorised'})
            if not r or r['kind']!='series' or not isinstance(r['data'].get('episode_list'),list):return s.send_json(400,{'code':'P0001','message':'unknown series or no episodes'})
            ep=next((e for e in r['data']['episode_list'] if e.get('id')==b['p_episode']),None)
            if not ep or b['p_status'] not in('draft','published'):return s.send_json(400,{'code':'P0001','message':'unknown episode or status'})
            import re as _r
            if b['p_status']=='published':
                if not str(ep.get('title') or '').strip():return s.send_json(400,{'code':'P0001','message':'an episode needs a title before it can be published'})
                if str(ep.get('url') or '').strip() and not _r.match(r'^https://(www\.)?(linkedin\.com|lnkd\.in)(/[^\s]*)?$',ep['url'],_r.I):return s.send_json(400,{'code':'P0001','message':'the episode link must be an https LinkedIn address'})
            ep['status']=b['p_status'];v=r.get('published_version')
            if r['status']=='published' and v:
                pv=next(x for x in ST['versions'] if x['record_id']==r['id'] and x['state']=='published' and x['version']==v)
                old={e['id']:e for e in pv['data'].get('episode_list') or [] if e.get('status')=='published'}
                pl=[]
                for e in r['data']['episode_list']:
                    if e['id']==b['p_episode']:
                        if b['p_status']=='published':pl.append(json.loads(json.dumps(e)))
                    elif e['id'] in old:pl.append(old[e['id']])
                nd=json.loads(json.dumps(pv['data']));nd['episode_list']=pl
                if nd!=pv['data']:
                    v=max(x['version'] for x in ST['versions'] if x['record_id']==r['id'] and x['state']=='published')+1
                    ST['versions'].append(dict(record_id=r['id'],version=v,note='Episode '+(ep.get('no') or '')+' '+('published' if b['p_status']=='published' else 'unpublished'),created_at=now(),data=nd,state='published'))
                    r['published_version']=v;r['current_version']=v
            audit('EPISODE_PUBLISH' if b['p_status']=='published' else 'EPISODE_UNPUBLISH',r['id'],{'episode':b['p_episode'],'title':ep.get('title'),'version':v,'live':r['status']=='published'});return s.send_json(200,v)
        if t=='rpc/unpublish_record':
            b=s.body();r=ST['records'][b['p_id']];r['status']='unpublished';r['published_version']=None;audit('UNPUBLISH',r['id'],{'title':r['data'].get('title')});return s.send_json(204,{})
        s.send_json(404,{'message':'mock: unhandled '+m+' '+p})
KEY='sb_publishable_MOCK'
def start(directory):
    socketserver.TCPServer.allow_reuse_address=True
    srv=socketserver.ThreadingTCPServer(('127.0.0.1',0),functools.partial(H,directory=directory));threading.Thread(target=srv.serve_forever,daemon=True).start();return srv
