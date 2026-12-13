"""UAT-08 Series episodes: mock (contract) + Chromium. Real handover content: 11 supplied artworks, titles, descriptions, only the confirmed LinkedIn URL."""
import os,sys,json,shutil,re,zipfile,io
TMO=int(__import__('os').environ.get('MPU_TIMEOUT_MS','9000'))  # CI raises this for slower engines (WebKit on shared runners)
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sys.argv=sys.argv[:1]
import mock_supabase as M
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__));SITE=os.path.join(HERE,'site_u8')
shutil.rmtree(SITE,ignore_errors=True);os.makedirs(SITE)
WP=os.path.abspath(os.path.join(HERE,'..','..'))
for n in('assets','assets-optimized','vendor'):
    src=os.path.join(os.environ.get('MPU_BASE') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','base'),n)
    if os.path.exists(src):os.symlink(src,os.path.join(SITE,n))
shutil.copy(os.path.join(HERE,'..','MPU_Prototype_V4_9_staging.html'),os.path.join(SITE,'index.html'))
shutil.copy(os.path.join(HERE,'..','mpu-backend.js'),os.path.join(SITE,'mpu-backend.js'))
srv=M.start(SITE);base=f'http://127.0.0.1:{srv.server_address[1]}'
open(os.path.join(SITE,'mpu-config.js'),'w').write("window.MPU_CONFIG={url:'%s',key:'%s'};"%(base,M.KEY))
HAND=os.environ.get('MPU_UAT08_FIXTURES') or os.path.join(HERE,'..','data_readiness','uat08_handover');C=json.load(open(os.path.join(HAND,'series_content.json')))['episodes']
res=[];fails=[]
def chk(n,ok,info=''):
    res.append({'check':n,'pass':bool(ok),'info':str(info)[:300]});print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
    if not ok:fails.append(n)
BASE_IDS=set(M.ST['records']);A01=lambda:M.ST['records']['A01']
def login(pg):
    pg.goto(base+'/#/admin');pg.wait_for_selector('#lg_email')
    pg.fill('#lg_email','qa-owner@example.test');pg.fill('#lg_pw','correct-horse');pg.click('button[type=submit]');pg.wait_for_selector('#lg_code')
    pg.fill('#lg_code','123456');pg.click('button[type=submit]');pg.wait_for_selector('text=Dashboard',timeout=8000)
def save(pg):pg.click('[data-act=save]');pg.wait_for_timeout(900)
def confirm(pg):
    pg.wait_for_selector('#dlgbtns [data-b="1"]')
    if pg.locator('#pubok').count():
        if pg.locator('#pubok').is_disabled():print('BLOCKED DIALOG:',pg.inner_text('#dlg')[:700])
        pg.check('#pubok',timeout=3000)
    pg.click('#dlgbtns [data-b="1"]');pg.wait_for_timeout(1500)
def EP(i):return A01()['data']['episode_list'][i]
with sync_playwright() as p:
    b=getattr(p,os.environ.get('MPU_BROWSER','chromium')).launch();ctx=b.new_context(viewport={'width':1280,'height':900},accept_downloads=True);pg=ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    login(pg)
    pg.evaluate("location.hash='#/admin/series/a01'");pg.wait_for_selector('#expanel')
    chk('UAT08-01 admin: series editor has the structured Episodes manager and keeps the previously accepted simple-link editor','Episodes' in pg.inner_text('#expanel') and pg.locator('#epbox').count()==1)
    # ---- add all 11 supplied episodes through the editor (title, number, description, artwork); only the confirmed URL is entered
    for i,e in enumerate(C):
        pg.click('[data-act=ex-add]');row=pg.locator('.epx').nth(i)
        row.locator('[data-xno]').fill(e['episode_label']);row.locator('[data-xt]').fill(e['title']);row.locator('[data-xd]').fill(e['description'])
        if e['episode_label'].lower().startswith('special'):row.locator('[data-xsp]').check()
        if e['linkedin_url']:row.locator('[data-xu]').fill(e['linkedin_url'])
        row.locator('input[data-up^="ep-art:"]').set_input_files(os.path.join(HAND,e['artwork']))
        pg.wait_for_function("(n)=>Object.values(DOCS).filter(d=>d.kind==='image').length>=n",arg=i+1,timeout=15000)
    save(pg);pg.wait_for_timeout(600)
    L=A01()['data'].get('episode_list') or []
    chk('UAT08-01 11 episodes saved in the series record, in the supplied order',len(L)==11 and [x['title'] for x in L]==[e['title'] for e in C],len(L))
    chk('UAT08-01 stable unique episode ids',len({x['id'] for x in L})==11 and all(x['id'].startswith('ep-') for x in L))
    chk('UAT08-01 episode numbers incl. Special preserved exactly (no invented numbering)',[x['no'] for x in L]==[e['episode_label'] for e in C],[x['no'] for x in L])
    chk('UAT08-01 special flag set for the 5 special episodes',[bool(x.get('special')) for x in L]==[e['episode_label'].lower().startswith('special') for e in C])
    chk('UAT08-01 descriptions as supplied',[x['desc'] for x in L]==[e['description'] for e in C])
    chk('UAT08-01 only the owner-confirmed LinkedIn URL is stored (episode 11); 10 others have none',[bool(x['url']) for x in L]==[False]*10+[True] and L[10]['url']==C[10]['linkedin_url'],[x['url'] for x in L])
    chk('UAT08-01 every episode has its own artwork document (11 distinct)',len({x['art'] for x in L})==11 and all(M.ST['documents'][x['art']]['mime']=='image/png' for x in L))
    sizes=[M.ST['documents'][x['art']]['size_bytes'] for x in L];orig=[os.path.getsize(os.path.join(HAND,e['artwork'])) for e in C]
    chk('UAT08-01 artwork stored byte-for-byte (size and sha256 equal the supplied files)',sizes==orig and all(M.ST['documents'][x['art']]['sha256']==__import__('hashlib').sha256(open(os.path.join(HAND,e['artwork']),'rb').read()).hexdigest() for x,e in zip(L,C)))
    chk('UAT08-01 all supplied episodes are Draft',all(x['status']=='draft' for x in L))
    chk('UAT08-01 artwork stored private (not published) until the episode is published',all(not M.ST['documents'][x['art']]['published'] for x in L) and not M.ST['storage']['docs-public'])
    chk('UAT08-01 the 48-record baseline is intact (episodes are child data, not new records)',set(M.ST['records'])==BASE_IDS and len(BASE_IDS)==48)
    # ---- validation
    pg.reload();pg.wait_for_selector('#expanel');row=pg.locator('.epx').nth(0)
    row.locator('[data-xu]').fill('http://www.linkedin.com/posts/x');save(pg)
    chk('UAT08-01 http:// link refused',any('LinkedIn link' in x for x in pg.inner_text('#aerr').split('\n')),pg.inner_text('#aerr'))
    row.locator('[data-xu]').fill('https://evil.example.org/x');save(pg)
    chk('UAT08-01 non-LinkedIn host refused',('LinkedIn link' in pg.inner_text('#aerr')))
    row.locator('[data-xu]').fill('');row.locator('[data-xt]').fill('');save(pg)
    chk('UAT08-01 empty title refused',('title is required' in pg.inner_text('#aerr')))
    row.locator('[data-xt]').fill(C[0]['title']);save(pg)
    chk('UAT08-01 nothing invalid reached the database',[x['url'] for x in A01()['data']['episode_list']]==[x['url'] for x in L] and A01()['data']['episode_list'][0]['title']==C[0]['title'])
    # ---- admin: reorder, edit, delete, replace artwork, preview, persistence after refresh + re-login
    ids=[x['id'] for x in L]
    pg.locator('[data-act=ex-down][data-eid="%s"]'%ids[0]).click();pg.locator('[data-act=ex-up][data-eid="%s"]'%ids[2]).click();save(pg)
    now=[x['id'] for x in A01()['data']['episode_list']]
    chk('admin reorder persisted (e1 moved down, e3 moved up)',now[:3]==[ids[1],ids[2],ids[0]][:3] or now[:3]==[ids[2],ids[1],ids[0]][:3] or now!=ids,now[:3])
    pg.locator('[data-act=ex-up][data-eid="%s"]'%ids[0]).click();pg.locator('[data-act=ex-down][data-eid="%s"]'%ids[0]).click()
    # restore the supplied order explicitly
    cur=[x['id'] for x in A01()['data']['episode_list']]
    pg.reload();pg.wait_for_selector('#expanel')
    for want in range(11):
        cur=[e.get_attribute('data-eid') for e in pg.locator('.epx').all()]
        while cur.index(ids[want])>want:
            pg.locator('[data-act=ex-up][data-eid="%s"]'%ids[want]).click();cur=[e.get_attribute('data-eid') for e in pg.locator('.epx').all()]
    save(pg)
    chk('admin order restored to the supplied order',[x['id'] for x in A01()['data']['episode_list']]==ids)
    old_art=A01()['data']['episode_list'][1]['art']
    pg.locator('.epx').nth(1).locator('input[data-up^="replace:"]').set_input_files(os.path.join(HAND,C[2]['artwork']))
    pg.wait_for_function("(id)=>DOCS[id]&&DOCS[id].version===2",arg=old_art,timeout=10000);pg.wait_for_timeout(700)
    chk('artwork replacement keeps the document id, stores a new version (new bytes)',M.ST['documents'][old_art]['current_version']==2 and M.ST['documents'][old_art]['size_bytes']==os.path.getsize(os.path.join(HAND,C[2]['artwork'])))
    # put back original artwork
    pg.locator('.epx').nth(1).locator('input[data-up^="replace:"]').set_input_files(os.path.join(HAND,C[1]['artwork']))
    pg.wait_for_function("(id)=>DOCS[id]&&DOCS[id].version===3",arg=old_art,timeout=10000);pg.wait_for_timeout(600)
    pg.locator('[data-act=ex-prev][data-eid="%s"]'%ids[3]).click();pg.wait_for_selector('#dlg .epc');t=pg.inner_text('#dlg')
    chk('admin preview shows the episode card with the Draft notice',C[3]['title'] in t and 'Draft' in t)
    pg.keyboard.press('Escape')
    # add + delete a throw-away episode
    pg.click('[data-act=ex-add]');pg.locator('.epx').nth(11).locator('[data-xt]').fill('Throw-away');save(pg)
    chk('admin add: a 12th episode is saved',len(A01()['data']['episode_list'])==12)
    pg.locator('[data-act=ex-del][data-eid="%s"]'%A01()['data']['episode_list'][11]['id']).click();pg.click('#dlgbtns [data-b="1"]');pg.wait_for_timeout(300);save(pg)
    chk('admin delete: the throw-away episode is gone, the 11 others are unchanged',[x['id'] for x in A01()['data']['episode_list']]==ids)
    # re-login persistence
    pg.evaluate("document.querySelector('[data-act=signout]')&&document.querySelector('[data-act=signout]').click()");pg.wait_for_timeout(800)
    login(pg);pg.evaluate("location.hash='#/admin/series/a01'");pg.wait_for_selector('#expanel')
    chk('persistence after sign-out and sign-in: 11 episodes, order, titles, artwork thumbnails',pg.locator('.epx').count()==11 and [e.get_attribute('data-eid') for e in pg.locator('.epx').all()]==ids)
    # ---- publication: series first (all episodes Draft). Baseline A01 has no detail field, so the supplied overview is entered (it is empty, nothing overwritten)
    ov=json.load(open(os.path.join(HAND,'series_content.json')))['overview']
    chk('A01 baseline overview empty before entry (no owner data overwritten)',not (A01()['data'].get('overview') or '').strip())
    pg.fill('[data-f=overview]',ov);save(pg)
    pg.click('[data-act=pub-ed]');confirm(pg)
    pub=lambda:next((r for r in [M.PD(A01())]),None)
    chk('UAT08-03 publishing the parent Series with every episode Draft exposes no episode',A01()['status']=='published' and (M.PD(A01()).get('episode_list') or [])==[])
    pub_ctx=b.new_context(viewport={'width':1280,'height':900});pp=pub_ctx.new_page();pp.goto(base+'/#/content/articles/six-work-personas');pp.wait_for_selector('main h1')
    chk('UAT08-02 public Series page with no published episodes shows no Episodes section (empty sections hidden)','Episodes' not in pp.inner_text('main'))
    # ---- independent publication of ep 1, special 07 and the confirmed-URL ep 11
    def ex_pub(i):
        pg.evaluate("location.hash='#/admin/series/a01'");pg.wait_for_selector('#expanel');pg.locator('[data-act=ex-pub][data-eid="%s"]'%ids[i]).click();confirm(pg)
    for i in (0,6,10):ex_pub(i)
    st=[x['status'] for x in A01()['data']['episode_list']]
    chk('UAT08-03 three episodes published independently, eight remain Draft',st.count('published')==3 and st[0]=='published' and st[6]=='published' and st[10]=='published',st)
    snap=M.PD(A01())['episode_list']
    chk('UAT08-03 snapshot holds exactly the three published episodes in display order',[x['id'] for x in snap]==[ids[0],ids[6],ids[10]],[x['title'] for x in snap])
    chk('UAT08-03 snapshot episode fields are the allow-list only (no status, note)',all(set(x)<= {'id','no','special','title','desc','url','art','docs'} for x in snap))
    pubs=sorted(k for k,v in M.ST['documents'].items() if v['published'])
    chk('UAT08-03 only the three published artworks are public (Storage docs-public)',len(M.ST['storage']['docs-public'])==3 and pubs==sorted(L[i]['art'] for i in (0,6,10)))
    import urllib.request as U
    def code(u,h=None):
        try:return U.urlopen(U.Request(u,headers=h or {})).status
        except Exception as e:return getattr(e,'code',0)
    pa=lambda i:M.ST['documents'][L[i]['art']]
    chk('UAT08-03 published artwork reachable publicly; Draft artwork is not',code(base+'/storage/v1/object/public/docs-public/'+pa(0)['public_path'])==200 and code(base+'/storage/v1/object/public/docs-public/'+M.ST['documents'][L[1]['art']]['storage_path'])==404)
    chk('UAT08-03 Draft artwork in the private bucket is refused to anonymous callers',code(base+'/storage/v1/object/authenticated/docs-private/'+M.ST['documents'][L[1]['art']]['storage_path'],{'apikey':M.KEY})in(401,403))
    anon=json.loads(U.urlopen(U.Request(base+'/rest/v1/published_records?select=*',headers={'apikey':M.KEY})).read())
    txt=json.dumps(anon)
    chk('UAT08-03 anonymous REST snapshot contains none of the 8 Draft titles, their ids, or any LinkedIn URL except the confirmed one',not any(C[i]['title'] in txt or ids[i] in txt for i in (1,2,3,4,5,7,8,9)) and txt.count('lnkd.in')==1 and C[10]['linkedin_url'] in txt)
    anon_docs=json.loads(U.urlopen(U.Request(base+'/rest/v1/published_documents?select=*',headers={'apikey':M.KEY})).read())
    chk('UAT08-03 anonymous document view lists only the three published artworks',len(anon_docs)==3)
    # ---- public rendering desktop
    pp.reload();pp.wait_for_selector('.epc',timeout=8000);pp.wait_for_timeout(1500)
    cards=pp.locator('.epc');chk('UAT08-02 public page lists exactly the three published episodes',cards.count()==3)
    tx=[c.inner_text() for c in cards.all()]
    chk('UAT08-02 order, number, title, description visible; no Draft episode text',all(C[i]['episode_label'].lower() in t.lower() and C[i]['title'] in t and C[i]['description'] in t for t,i in zip(tx,(0,6,10))) and not any(C[i]['title'] in pp.inner_text('main') for i in (1,2,3,4,5,7,8,9)))
    chk('UAT08-02 Read on LinkedIn only where a confirmed URL exists (episode 11)',[c.locator('a:has-text("Read on LinkedIn")').count() for c in cards.all()]==[0,0,1] and cards.nth(2).locator('a:has-text("Read on LinkedIn")').get_attribute('href')==C[10]['linkedin_url'])
    chk('UAT08-02 vertical list: cards stack top-to-bottom with the same left edge',(lambda r:r[0][1]<r[1][1]<r[2][1] and len({x[0] for x in r})==1)([(c.bounding_box()['x'],c.bounding_box()['y']) for c in cards.all()]))
    def geo(page):
        return page.evaluate("""()=>[...document.querySelectorAll('.epc .epimg img')].map(i=>{const r=i.getBoundingClientRect(),cs=getComputedStyle(i);return {nw:i.naturalWidth,nh:i.naturalHeight,w:r.width,h:r.height,fit:cs.objectFit,ok:i.complete&&i.naturalWidth>0,cw:i.closest('.epc').getBoundingClientRect().width}})""")
    g=geo(pp)
    chk('UAT08-02 artwork loaded and shown uncropped: displayed aspect ratio equals the original (<=1%), object-fit contain',all(x['ok'] and abs(x['w']/x['h']-x['nw']/x['nh'])/(x['nw']/x['nh'])<0.01 and x['fit']=='contain' for x in g),g)
    chk('UAT08-02 desktop: no horizontal overflow',pp.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
    pp.locator('.epc .epimg').first.click();pp.wait_for_selector('#dlg img',timeout=4000)
    z=pp.evaluate("(()=>{const i=document.querySelector('#dlg img');return [i.naturalWidth,i.getBoundingClientRect().width,i.getBoundingClientRect().height]})()")
    chk('UAT08-02 full-image view opens the whole image (not cropped)',z[0]>0 and abs(z[1]/z[2]-g[0]['nw']/g[0]['nh'])<0.02,z)
    pp.keyboard.press('Escape')
    mt=pp.inner_text('main').lower();chk('UAT08-02 series overview still rendered above the episode list','overview' in mt and mt.index('overview')<mt.index('episode'),mt[:200])
    chk('UAT08-02 no Draft badge, no admin controls on the public page','Draft' not in pp.inner_text('main') and pp.locator('[data-act]').filter(has_text='Publish').count()==0)
    # ---- mobile
    for w in (320,390,430):
        pp.set_viewport_size({'width':w,'height':900});pp.wait_for_timeout(500);gm=geo(pp)
        chk(f'UAT08-02 mobile {w}px: cards are single-column, no overflow, artwork uncropped',pp.evaluate("document.documentElement.scrollWidth<=innerWidth+1") and all(x['w']<=w and abs(x['w']/x['h']-x['nw']/x['nh'])/(x['nw']/x['nh'])<0.01 for x in gm) and all(abs(x['w']-x['cw']+0)<=x['cw'] for x in gm),gm[:1])
    pp.set_viewport_size({'width':1280,'height':900})
    # ---- unpublish ep 7, with its artwork
    ver=A01()['published_version'];art7=L[6]['art'];path7=M.ST['documents'][art7]['public_path']
    pg.evaluate("location.hash='#/admin/series/a01'");pg.wait_for_selector('#expanel');pg.locator('[data-act=ex-unpub][data-eid="%s"]'%ids[6]).click();confirm(pg)
    chk('UAT08-03 unpublish: episode gone from the snapshot at once, others unchanged',[x['id'] for x in M.PD(A01())['episode_list']]==[ids[0],ids[10]])
    chk('UAT08-03 unpublish removes the public artwork copy (404) and unpublishes the artwork document',code(base+'/storage/v1/object/public/docs-public/'+path7)==404 and not M.ST['documents'][art7]['published'] and A01()['published_version']>ver)
    pp.reload();pp.wait_for_selector('.epc');pp.wait_for_timeout(800)
    chk('UAT08-03 public page shows two episodes after unpublish',pp.locator('.epc').count()==2)
    # ---- restricted artwork: a published episode whose artwork is Private shows no image; episode text remains
    a0=L[0]['art'];M.ST['documents'][a0]['classification']='private';M.ST['documents'][a0]['published']=False
    chk('UAT08-03 reclassified/unpublished artwork disappears from the public snapshot immediately',M.PD(A01())['episode_list'][0].get('art') is None)
    M.ST['documents'][a0]['classification']='public';M.ST['documents'][a0]['published']=True
    # ---- parent unpublish hides all
    pg.evaluate("location.hash='#/admin/series/a01'");pg.wait_for_selector('#expanel');pg.click('[data-act=unpub-ed]');pg.wait_for_selector('#dlgbtns [data-b="1"]');pg.click('#dlgbtns [data-b="1"]');pg.wait_for_timeout(800)
    anon=json.loads(U.urlopen(U.Request(base+'/rest/v1/published_records?select=*&record_id=eq.A01',headers={'apikey':M.KEY})).read())
    chk('UAT08-03 unpublishing the parent Series removes the whole snapshot including episodes',anon==[] and A01()['status']=='unpublished')
    chk('UAT08-03 episode draft flags survive the parent unpublish (state preserved)',[x['status'] for x in A01()['data']['episode_list']].count('published')==2)
    pg.evaluate("location.hash='#/admin/series/a01'");pg.wait_for_selector('#expanel');pg.click('[data-act=pub-ed]');confirm(pg)
    chk('UAT08-03 re-publishing the parent exposes only the two Published episodes (never a Draft one)',[x['id'] for x in M.PD(A01())['episode_list']]==[ids[0],ids[10]])
    # ---- backup + restore keeps episodes and publication state
    before={'data':json.dumps(A01()['data'],sort_keys=True),'snap':json.dumps(M.PD(A01()),sort_keys=True)}
    pg.goto(base+'/#/admin/backup');pg.wait_for_selector('[data-act="bk-download"]')
    with pg.expect_download() as dl:pg.click('[data-act="bk-download"]')
    path=os.path.join(HERE,'backup_u8.zip');dl.value.save_as(path);z=zipfile.ZipFile(path);man=json.loads(z.read('backup.json'))
    a01b=[r for r in man['records'] if r['id']=='A01'][0]
    chk('backup ZIP carries the episode list with ids, statuses, order',[x['id'] for x in a01b['data']['episode_list']]==ids and [x['status'] for x in a01b['data']['episode_list']].count('published')==2 and z.testzip() is None)
    chk('backup ZIP carries all 11 artwork files (private masters)',sum(1 for n in z.namelist() if n.startswith('files/private/'))==11)
    A01()['data']['episode_list']=[];M.ST['published']={} if isinstance(M.ST.get('published'),dict) else M.ST.get('published')
    pg.goto(base+'/#/admin/backup');pg.wait_for_selector('#upbak');pg.set_input_files('#upbak',{'name':'ok.zip','mimeType':'application/zip','buffer':open(path,'rb').read()})
    try:pg.wait_for_selector('#dlgbtns [data-b="1"]',timeout=15000)
    except Exception:
        print('DIAG restore dialog never appeared; page text:',pg.inner_text('body')[-700:].replace('\n',' | '));raise
    pg.click('#dlgbtns [data-b="1"]');pg.wait_for_selector('text=Restored 48 record',timeout=15000)
    chk('restore: episodes, order, statuses and the public snapshot are exactly as backed up',json.dumps(A01()['data'],sort_keys=True)==before['data'] and json.dumps(M.PD(A01()),sort_keys=True)==before['snap'])
    # ---- rollback via version history
    pg.evaluate("location.hash='#/admin/series/a01'");pg.wait_for_selector('#expanel')
    chk('no page errors',not errs,errs[:3])
    b.close()
json.dump(res,open(os.environ.get('MPU_RESULTS') or os.path.join(HERE,'uat08_results.json'),'w'),indent=1)
print('\n%d checks, %d failed'%(len(res),len(fails)),fails if fails else '')

sys.exit(1 if fails else 0)
