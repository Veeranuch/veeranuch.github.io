"""UAT-08 episode supporting documents (several PDFs per episode) through the structured episode_list engine. Mock + Chromium.
Adapted from the Codex offline reference (it targeted the legacy text format; this targets episode_list[].docs and migration 018)."""
import os,sys,json,shutil,re
TMO=int(__import__('os').environ.get('MPU_TIMEOUT_MS','9000'))  # CI raises this for slower engines (WebKit on shared runners)
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.argv=sys.argv[:1]
import mock_supabase as M
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__));SITE=os.path.join(HERE,'site_u8pdf')
shutil.rmtree(SITE,ignore_errors=True);os.makedirs(SITE)
WP=os.path.abspath(os.path.join(HERE,'..','..'))
for n in('assets','assets-optimized','vendor'):
    src=os.path.join(os.environ.get('MPU_BASE') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','base'),n)
    if os.path.exists(src):os.symlink(src,os.path.join(SITE,n))
shutil.copy(os.path.join(HERE,'..','MPU_Prototype_V4_9_staging.html'),os.path.join(SITE,'index.html'))
shutil.copy(os.path.join(HERE,'..','mpu-backend.js'),os.path.join(SITE,'mpu-backend.js'))
srv=M.start(SITE);base=f'http://127.0.0.1:{srv.server_address[1]}'
open(os.path.join(SITE,'mpu-config.js'),'w').write("window.MPU_CONFIG={url:'%s',key:'%s'};"%(base,M.KEY))
FIX=os.path.join(HERE,'fixtures');TMP=os.path.join(HERE,'_tmp_pdf');os.makedirs(TMP,exist_ok=True)
def mkpdf(path,pages):
    objs=[];kids=' '.join('%d 0 R'%(4+2*i) for i in range(pages))
    objs.append('<< /Type /Catalog /Pages 2 0 R >>');objs.append('<< /Type /Pages /Kids [%s] /Count %d >>'%(kids,pages));objs.append('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    for i in range(pages):
        st='BT /F1 24 Tf 72 700 Td (Synthetic test page %d of %d) Tj ET'%(i+1,pages)
        objs.append('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>'%(5+2*i))
        objs.append('<< /Length %d >>\nstream\n%s\nendstream'%(len(st),st))
    out=b'%PDF-1.4\n';offs=[]
    for n,o in enumerate(objs):offs.append(len(out));out+=('%d 0 obj\n%s\nendobj\n'%(n+1,o)).encode()
    x=len(out);out+=('xref\n0 %d\n0000000000 65535 f \n'%(len(objs)+1)).encode()+''.join('%010d 00000 n \n'%o for o in offs).encode()
    out+=('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n'%(len(objs)+1,x)).encode();open(path,'wb').write(out)
P14=os.path.join(TMP,'synthetic_14_pages.pdf');mkpdf(P14,14)
S1=os.path.join(FIX,'sample1.pdf');S2=os.path.join(FIX,'sample2.pdf')
res=[];fails=[]
def chk(n,ok,info=''):
    res.append({'check':n,'pass':bool(ok),'info':str(info)[:300]});print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
    if not ok:fails.append(n)
A01=lambda:M.ST['records']['A01']
def login(pg):
    pg.goto(base+'/#/admin');pg.wait_for_selector('#lg_email');pg.fill('#lg_email','qa-owner@example.test');pg.fill('#lg_pw','correct-horse');pg.click('button[type=submit]');pg.wait_for_selector('#lg_code')
    pg.fill('#lg_code','123456');pg.click('button[type=submit]');pg.wait_for_selector('text=Dashboard',timeout=8000)
def go(pg,h):pg.evaluate("location.hash=%r"%h);pg.wait_for_timeout(700)
def confirm(pg):
    pg.wait_for_selector('#dlgbtns [data-b="1"]')
    if pg.locator('#pubok').count():pg.check('#pubok',timeout=3000)
    pg.click('#dlgbtns [data-b="1"]');pg.wait_for_timeout(1500)
BASE=len(M.ST['records'])
with sync_playwright() as p:
    b=getattr(p,os.environ.get('MPU_BROWSER','chromium')).launch();ctx=b.new_context(viewport={'width':1280,'height':900},accept_downloads=True);pg=ctx.new_page();pg.set_default_timeout(TMO)
    if os.environ.get('CI'):
        pg.on('console',lambda m:print('DIAG console',m.type,m.text[:200]) if m.type in('error','warning') else None);pg.on('pageerror',lambda e:print('DIAG pageerror',str(e)[:200]));pg.on('requestfailed',lambda r:print('DIAG requestfailed',r.url[-60:],r.failure));pg.on('response',lambda r:print('DIAG response',r.status,r.url[-50:],r.headers.get('content-type')) if ('vendor' in r.url or r.status>=400) else None)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    login(pg);go(pg,'#/admin/series/a01');pg.wait_for_selector('#expanel')
    for i in range(2):
        pg.click('[data-act=ex-add]');pg.locator('.epx').nth(i).locator('[data-xt]').fill('PDF episode %d'%(i+1))
    pg.fill('[data-f=overview]','Synthetic overview for the PDF test.')
    row=lambda i:pg.locator('.epx').nth(i)
    def up(i,path,n):
        row(i).locator('input[data-up^="ep-doc:"]').set_input_files(path);pg.wait_for_function("(n)=>Object.values(DOCS).filter(d=>d.kind!=='image').length>=n",arg=n,timeout=15000);pg.wait_for_timeout(300)
    up(0,P14,1);up(0,S1,2);up(1,S2,3)
    pg.click('[data-act=save]');pg.wait_for_timeout(900)
    L=A01()['data']['episode_list'];docs=M.ST['documents']
    chk('Several PDFs attach to one episode (2 on episode 1, 1 on episode 2) via the structured episode_list',len(L)==2 and len(L[0]['docs'])==2 and len(L[1]['docs'])==1 and all(docs[i]['mime']=='application/pdf' for e in L for i in e['docs']))
    chk('Supporting documents are separate from episode artwork',all(e.get('art') is None for e in L))
    chk('Uploaded PDFs are Private drafts by default (nothing public)',all(not docs[i]['published'] and docs[i]['classification']!='public' for e in L for i in e['docs']) and not M.ST['storage']['docs-public'])
    chk('Legacy text episode field is not touched by structured episodes',(A01()['data'].get('episodes') or '').count('doc:')==0)
    pg.reload();pg.wait_for_selector('#expanel')
    ids1=list(L[0]['docs']);ids2=list(L[1]['docs'])
    chk('Persistence after reload: each episode lists its own documents, in order',[pg.locator('.epx').nth(0).locator('[data-dt]').nth(k).input_value() for k in range(2)]==[docs[i]['title'] for i in ids1] and row(1).locator('[data-dt]').count()==1)
    # metadata edit persists
    row(0).locator('[data-dt]').first.fill('Pre-investigation (renamed)');row(0).locator('[data-dt]').first.dispatch_event('change');pg.wait_for_timeout(500)
    chk('Document title edit applies to the file record',docs[ids1[0]]['title']=='Pre-investigation (renamed)')
    # preview in admin: PDF.js without download/print
    def viewer_ok(page,doc,pages,label):
        page.evaluate("location.hash='#/doc/%s'"%doc);page.wait_for_selector('#sheet canvas[data-rendered="1"]',timeout=15000)
        ok=True
        for i in range(pages):
            if i:
                old=page.locator('#sheet canvas').element_handle();page.click('#vnext');old.wait_for_element_state('hidden')
            page.wait_for_selector('#sheet canvas[data-rendered="1"]')
            ok&=page.inner_text('#vpage')==f'{i+1} / {pages}'
            ok&=page.locator('[download],embed,object,iframe,button:has-text("Print"),button:has-text("Download"),a:has-text("Download")').count()==0
        chk(label,ok)
        page.click('#vclose');page.wait_for_timeout(300)
    viewer_ok(pg,ids1[0],14,'Owner preview: all 14 PDF.js pages render, no download/print/embed controls (1280)')
    go(pg,'#/admin/series/a01');pg.wait_for_selector('#expanel')
    # classification public for episode 1 docs; episode 2 doc stays Private
    for i in ids1:
        pg.locator('select[data-vis="%s"]'%i).select_option('public');pg.wait_for_timeout(400)
    chk('Class change applied per document',all(docs[i]['classification']=='public' for i in ids1) and docs[ids2[0]]['classification']!='public')
    # reorder documents on episode 1, then replace one
    pg.locator('[data-act=ex-docdown][data-eid="%s"][data-id="%s"]'%(L[0]['id'],ids1[0])).click();pg.click('[data-act=save]');pg.wait_for_timeout(800)
    chk('Document order inside an episode persists',A01()['data']['episode_list'][0]['docs']==[ids1[1],ids1[0]])
    pg.locator('[data-act=ex-docup][data-eid="%s"][data-id="%s"]'%(L[0]['id'],ids1[0])).click();pg.click('[data-act=save]');pg.wait_for_timeout(800)
    chk('Order restored (up)',A01()['data']['episode_list'][0]['docs']==ids1)
    row(0).locator('input[data-up="replace:%s"]'%ids1[1]).set_input_files(S2);pg.wait_for_function("(id)=>DOCS[id]&&DOCS[id].version===2",arg=ids1[1],timeout=10000);pg.wait_for_timeout(500)
    chk('Replace keeps the document id/links and stores version 2',docs[ids1[1]]['current_version']==2 and A01()['data']['episode_list'][0]['docs']==ids1)
    # publish series then episode 1 only
    pg.click('[data-act=save]');pg.wait_for_timeout(600);pg.click('[data-act=pub-ed]');confirm(pg)
    go(pg,'#/admin/series/a01');pg.wait_for_selector('#expanel');pg.locator('[data-act=ex-pub][data-eid="%s"]'%L[0]['id']).click();confirm(pg)
    snap=M.PD(A01())['episode_list']
    chk('Episode publication publishes its public documents; the other episode and its Private document stay hidden',len(snap)==1 and snap[0]['docs']==ids1 and ids2[0] not in json.dumps(M.PD(A01())))
    chk('docs-public holds exactly the two published PDFs of episode 1',len(M.ST['storage']['docs-public'])==2)
    # public rendering + viewer, three widths
    pub=b.new_context(viewport={'width':1280,'height':900});pp=pub.new_page();pp.set_default_timeout(TMO)
    pp.goto(base+'/#/content/articles/six-work-personas');pp.wait_for_selector('.epc')
    chips=pp.locator('.epc a[href^="#/doc/"]')
    chk('Public card shows one "View document" chip per supporting document of the published episode',chips.count()==2 and pp.locator('.epc').count()==1)
    chk('No Draft episode and no Private document name publicly','PDF episode 2' not in pp.inner_text('main') and docs[ids2[0]]['title'] not in pp.inner_text('main'))
    for w in (1280,390,320):
        pp.set_viewport_size({'width':w,'height':844});pp.goto(base+'/#/content/articles/six-work-personas');pp.wait_for_selector('.epc')
        ov=pp.evaluate('document.documentElement.scrollWidth-innerWidth')
        chk(f'Public {w}px: episode documents listed without horizontal overflow',ov<=1 and pp.locator('.epc a[href^="#/doc/"]').count()==2,ov)
        viewer_ok(pp,ids1[0],14 if False else 14,f'Public {w}px: 14 PDF.js pages render, no download/print/embed')
    # private doc not reachable publicly
    pp.evaluate("location.hash='#/doc/%s'"%ids2[0]);pp.wait_for_timeout(1200)
    chk('A Private/unpublished episode document is not viewable publicly',pp.locator('#sheet canvas[data-rendered="1"]').count()==0)
    import urllib.request as U
    def code(u,h=None):
        try:return U.urlopen(U.Request(u,headers=h or {})).status
        except Exception as e:return getattr(e,'code',0)
    chk('Storage: private object refused to anon, public object served',code(base+'/storage/v1/object/authenticated/docs-private/'+docs[ids2[0]]['storage_path'],{'apikey':M.KEY}) in(401,403) and code(base+'/storage/v1/object/public/docs-public/'+docs[ids1[0]]['public_path'])==200)
    # document-level unpublish propagates
    pg.evaluate("location.hash='#/admin/series/a01'");pg.wait_for_selector('#expanel');pg.locator('[data-act=docunpub][data-id="%s"]'%ids1[1]).click();pg.wait_for_timeout(1500)
    snap=M.PD(A01())['episode_list'][0]
    chk('Document-level unpublish removes only that document from the public episode at once',snap['docs']==[ids1[0]] and len(M.ST['storage']['docs-public'])==1)
    pp.goto(base+'/#/content/articles/six-work-personas');pp.reload();pp.wait_for_selector('.epc');chk('Public page follows (one chip left)',pp.locator('.epc a[href^="#/doc/"]').count()==1)
    # detach and delete
    pg.evaluate("location.hash='#/admin/series/a01'");pg.wait_for_selector('#expanel')
    pg.locator('[data-act=ex-docdel][data-eid="%s"][data-id="%s"]'%(L[0]['id'],ids1[1])).click();pg.click('[data-act=save]');pg.wait_for_timeout(700)
    chk('Detach removes the document from the episode but keeps the file',ids1[1] not in A01()['data']['episode_list'][0]['docs'] and ids1[1] in docs)
    pg.locator('[data-act=doc-remove][data-id="%s"]'%ids2[0]).first.click();pg.click('#dlgbtns [data-b="1"]');pg.wait_for_timeout(1200)
    chk('Delete file removes it everywhere (library, episode, Storage)',ids2[0] not in docs and ids2[0] not in json.dumps(A01()['data']) and not any(ids2[0] in k for k in M.ST['storage']['docs-private']))
    # backup + restore
    pg.goto(base+'/#/admin/backup');pg.wait_for_selector('[data-act="bk-download"]')
    with pg.expect_download() as dl:pg.click('[data-act="bk-download"]')
    path=os.path.join(TMP,'bk.zip');dl.value.save_as(path)
    before=(json.dumps(A01()['data'],sort_keys=True),json.dumps(M.PD(A01()),sort_keys=True))
    A01()['data']['episode_list']=[];pg.goto('about:blank');pg.goto(base+'/#/admin/backup');pg.wait_for_timeout(1500);pg.wait_for_selector('#upbak');pg.set_input_files('#upbak',{'name':'b.zip','mimeType':'application/zip','buffer':open(path,'rb').read()})
    pg.wait_for_selector('#dlgbtns [data-b="1"]');pg.click('#dlgbtns [data-b="1"]');pg.wait_for_selector('text=Restored 48 record',timeout=15000);pg.wait_for_timeout(800)
    after=(json.dumps(A01()['data'],sort_keys=True),json.dumps(M.PD(A01()),sort_keys=True))
    chk('Backup/restore: episode documents, order and public snapshot identical',after==before)
    # rollback: older version has the 2-doc state
    vs=[v for v in M.ST['versions'] if v['record_id']=='A01' and v['state']=='published']
    chk('Version history keeps each publication of the episode documents',len(vs)>=2,len(vs))
    chk('No page errors',not errs,errs[:2]);chk('48-record baseline intact',len(M.ST['records'])==BASE)
    b.close()
json.dump(res,open(os.environ.get('MPU_RESULTS') or os.path.join(HERE,'uat08_pdf_results.json'),'w'),indent=1)
shutil.rmtree(TMP,ignore_errors=True)
print('\n%d checks, %d failed'%(len(res),len(fails)),fails if fails else '')
sys.exit(1 if fails else 0)
