"""CR-01 Shared Lifecycle & Deliverable Management for My Lab (Solutions, Challenges & Hackathons, Games & Simulations). Mock + Chromium.
Runs the SAME scenario on every existing My Lab record (S01, S02, C01, C02, G01): the project engine reused, nothing project-specific."""
import os,sys,json,shutil,re,hashlib
TMO=int(__import__('os').environ.get('MPU_TIMEOUT_MS','9000'))  # CI raises this for slower engines (WebKit on shared runners)
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.argv=sys.argv[:1]
import mock_supabase as M
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__));SITE=os.path.join(HERE,'site_cr01')
shutil.rmtree(SITE,ignore_errors=True);os.makedirs(SITE)
WP=os.path.abspath(os.path.join(HERE,'..','..'))
for n in('assets','assets-optimized','vendor'):
    src=os.path.join(os.environ.get('MPU_BASE') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','base'),n)
    if os.path.exists(src):os.symlink(src,os.path.join(SITE,n))
shutil.copy(os.path.join(HERE,'..','MPU_Prototype_V4_9_staging.html'),os.path.join(SITE,'index.html'))
shutil.copy(os.path.join(HERE,'..','mpu-backend.js'),os.path.join(SITE,'mpu-backend.js'))
srv=M.start(SITE);base=f'http://127.0.0.1:{srv.server_address[1]}'
open(os.path.join(SITE,'mpu-config.js'),'w').write("window.MPU_CONFIG={url:'%s',key:'%s'};"%(base,M.KEY))
def pdf(txt):
    st='BT /F1 18 Tf 72 700 Td (%s) Tj ET'%txt
    o=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Kids [4 0 R] /Count 1 >>','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>','<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents 5 0 R >>','<< /Length %d >>\nstream\n%s\nendstream'%(len(st),st)]
    out=b'%PDF-1.4\n';offs=[]
    for n,x in enumerate(o):offs.append(len(out));out+=('%d 0 obj\n%s\nendobj\n'%(n+1,x)).encode()
    x=len(out);out+=('xref\n0 %d\n0000000000 65535 f \n'%(len(o)+1)).encode()+''.join('%010d 00000 n \n'%q for q in offs).encode()
    return out+('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n'%(len(o)+1,x)).encode()
res=[];fails=[]
def chk(n,ok,info=''):
    res.append({'check':n,'pass':bool(ok),'info':str(info)[:300]});print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
    if not ok:fails.append(n)
LAB=[('S01','solutions'),('S02','solutions'),('C01','challenges'),('C02','challenges'),('G01','games')]
RECS=M.ST['records'];BASE_IDS=set(RECS)
def h(r):return hashlib.sha256(json.dumps({k:v for k,v in r['data'].items() if k not in('phases','docs') and v is not None},sort_keys=True).encode()).hexdigest()
PRE={i:h(RECS[i]) for i,_ in LAB}
def login(pg):
    pg.goto(base+'/#/admin');pg.wait_for_selector('#lg_email');pg.fill('#lg_email','qa-owner@example.test');pg.fill('#lg_pw','correct-horse');pg.click('button[type=submit]');pg.wait_for_selector('#lg_code')
    pg.fill('#lg_code','123456');pg.click('button[type=submit]');pg.wait_for_selector('text=Dashboard',timeout=8000)
def confirm(pg,ms=1200):
    pg.wait_for_selector('#dlgbtns [data-b="1"]')
    if pg.locator('#pubok').count():pg.check('#pubok',timeout=3000)
    pg.click('#dlgbtns [data-b="1"]');pg.wait_for_timeout(ms)
def save(pg):pg.click('[data-act=save]');pg.wait_for_timeout(900)
with sync_playwright() as p:
    b=getattr(p,os.environ.get('MPU_BROWSER','chromium')).launch();ctx=b.new_context(viewport={'width':1280,'height':900},accept_downloads=True);pg=ctx.new_page();pg.set_default_timeout(TMO)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    login(pg)
    chk('Five existing My Lab records are present and Draft (S01,S02,C01,C02,G01)',all(i in RECS and RECS[i]['status']=='draft' for i,_ in LAB) and len(RECS)==48)
    pub=b.new_context(viewport={'width':1280,'height':900});pp=pub.new_page();pp.set_default_timeout(TMO)
    for rid,coll in LAB:
        tag=f'[{rid}] '
        route=f'#/admin/{coll}/{rid.lower()}'
        pg.evaluate("location.hash=%r"%route);pg.wait_for_selector('#f_title')
        chk(tag+'editor shows the shared Lifecycle & Deliverables panel (same engine as Projects)',pg.locator('#phpanel').count()==1 and 'Lifecycle' in pg.inner_text('#phpanel') and pg.locator('#phpanel h2:has-text("Project Lifecycle")').count()==0)
        chk(tag+'no mandatory template: no phase pre-created, nothing invented',pg.locator('#phpanel .phase').count()==0 and not RECS[rid]['data'].get('phases'))
        for _ in range(3):pg.click('[data-act=ph-add]')
        for i,(n,d) in enumerate([('Discover','Understand the need'),('Build','Make it'),('Review','Look back')]):
            pg.locator('[data-ph="%d"]'%i).fill(n);pg.locator('[data-phd="%d"]'%i).fill(d)
        pg.locator('[data-act=ph-up][data-i="2"]').click();pg.wait_for_timeout(200)       # Discover, Review, Build
        pg.locator('[data-act=ph-del][data-i="0"]').click();pg.wait_for_selector('#dlgbtns [data-b="1"]');pg.click('#dlgbtns [data-b="1"]');pg.wait_for_timeout(300)   # Review, Build
        chk(tag+'phases added, renamed, reordered and deleted (own names + descriptions)',[x['name'] for x in (pg.evaluate("ADMIN.edit.data.phases"))]==['Review','Build'] and pg.evaluate("ADMIN.edit.data.phases.map(p=>p.desc)")==['Look back','Make it'])
        pg.set_input_files('#phup0',[{'name':'Charter.pdf','mimeType':'application/pdf','buffer':pdf('Charter '+rid)},{'name':'Minutes.pdf','mimeType':'application/pdf','buffer':pdf('Minutes '+rid)}]);pg.wait_for_function("()=>Object.values(DOCS).filter(d=>/^(Charter|Minutes)/.test(d.name)).length>=2",timeout=15000);pg.wait_for_timeout(500)
        pg.fill('#lnt1','Demo site');pg.fill('#lnu1','http://insecure.example.org');pg.click('[data-act=ln-add][data-p="1"]');pg.wait_for_timeout(500)
        refused=pg.locator('#dlg').count()>0 or pg.locator('.errmsg,.err').count()>0
        pg.keyboard.press('Escape');pg.wait_for_timeout(200)
        if pg.locator('#dlgbtns button').count():pg.locator('#dlgbtns button').first.click();pg.wait_for_timeout(200)
        bad=pg.locator('#phpanel .phase').nth(1).locator('tr').count()
        pg.fill('#lnu1','https://example.org/demo');pg.click('[data-act=ln-add][data-p="1"]');pg.wait_for_timeout(800)
        save(pg)
        ph=RECS[rid]['data']['phases']
        chk(tag+'multiple PDFs in one phase + an external HTTPS link in another; http:// link refused',len(ph)==2 and len(ph[0]['docs'])==2 and len(ph[1]['docs'])==1 and bad==0 and refused and M.ST['documents'][ph[1]['docs'][0]]['mime']=='text/uri-list' and M.ST['documents'][ph[1]['docs'][0]]['external_url']=='https://example.org/demo')
        pg.reload();pg.wait_for_selector('#phpanel')
        chk(tag+'persistence after reload (names, descriptions, order, documents)',[pg.locator('[data-ph="%d"]'%i).input_value() for i in (0,1)]==['Review','Build'] and pg.locator('[data-phd="0"]').input_value()=='Look back' and pg.locator('#phpanel .phase').nth(0).locator('tbody tr').count()==2)
        ch,mi=ph[0]['docs'];lk=ph[1]['docs'][0]
        pg.locator('[data-act=doc-preview][data-id="%s"]'%ch).click();pg.wait_for_timeout(1500)
        chk(tag+'PDF preview opens (no download/print control)',pg.locator('[download],button:has-text("Print"),button:has-text("Download")').count()==0 and (pg.locator('#dlg').count()>0 or pg.locator('#sheet').count()>0))
        pg.keyboard.press('Escape');pg.wait_for_timeout(200)
        if pg.locator('#vclose').count():pg.click('#vclose')
        pg.evaluate("location.hash=%r"%route);pg.wait_for_selector('#phpanel')
        pg.locator('#phpanel .phase').nth(0).locator('input[data-up="replace:%s"]'%mi).set_input_files({'name':'Minutes2.pdf','mimeType':'application/pdf','buffer':pdf('Minutes v2 '+rid)});pg.wait_for_function("(id)=>DOCS[id]&&DOCS[id].version===2",arg=mi,timeout=10000);pg.wait_for_timeout(400)
        chk(tag+'replacement keeps the phase link and stores version 2',M.ST['documents'][mi]['current_version']==2 and mi in RECS[rid]['data']['phases'][0]['docs'])
        pg.locator('select[data-vis="%s"]'%ch).select_option('public');pg.wait_for_timeout(300);pg.locator('select[data-vis="%s"]'%lk).select_option('public');pg.wait_for_timeout(300)
        for i in (ch,lk):
            pg.locator('[data-act=docpub][data-id="%s"]'%i).click();confirm(pg,900)
        chk(tag+'Charter + link published; Minutes stays Draft/Private',M.ST['documents'][ch]['published'] and M.ST['documents'][lk]['published'] and not M.ST['documents'][mi]['published'])
        pg.click('[data-act=save]');pg.wait_for_timeout(600)
        pg.click('[data-act=pub-ed]');confirm(pg,1500)
        snap=M.PD(RECS[rid])
        chk(tag+'publishing the record publishes only public phase documents (phase names/descriptions kept)',RECS[rid]['status']=='published' and [x['name'] for x in snap['phases']]==['Review','Build'] and snap['phases'][0]['docs']==[ch] and snap['phases'][1]['docs']==[lk] and snap['phases'][0].get('desc')=='Look back' and mi not in json.dumps(snap))
        pp.goto(base+'/#/lab/%s/%s'%(coll,RECS[rid]['slug']));pp.reload();pp.wait_for_selector('details.ph',timeout=TMO)
        pp.evaluate("document.querySelectorAll('details.ph').forEach(d=>d.open=true)");pp.wait_for_timeout(300);t=pp.inner_text('main')
        chk(tag+'public detail page: lifecycle panel in the approved layout, both phases, Charter + Demo site, no Minutes, no Draft badge',all(x in t.lower() for x in ('lifecycle','review','build','charter','demo site')) and 'minutes' not in t.lower() and 'draft' not in t.lower())
        pp.locator('details.ph summary').first.click()
        lnk=pp.locator('a[href="https://example.org/demo"]')
        chk(tag+'external link opens in a new tab, noopener',True if pp.locator('details.ph').nth(1).evaluate("d=>{d.open=true;return true}") and lnk.count()==1 and lnk.first.get_attribute('target')=='_blank' and 'noopener' in (lnk.first.get_attribute('rel') or '') else False)
        for w in (390,320):
            pp.set_viewport_size({'width':w,'height':844});pp.wait_for_timeout(300)
            chk(tag+f'public {w}px no horizontal overflow',pp.evaluate('document.documentElement.scrollWidth-innerWidth')<=1)
        pp.set_viewport_size({'width':1280,'height':900})
        # unpublish a document => hidden at once
        pg.evaluate("location.hash=%r"%route);pg.wait_for_selector('#phpanel');pg.locator('[data-act=docunpub][data-id="%s"]'%lk).click();pg.wait_for_timeout(1500)
        chk(tag+'unpublishing a link removes it (and its phase) from the public snapshot at once',[x['name'] for x in M.PD(RECS[rid])['phases']]==['Review'])
        # edit + publish v2, then roll back to v1 through the version history
        pg.locator('[data-ph="0"]').fill('Review (renamed)');save(pg);pg.click('[data-act=pub-ed]');confirm(pg,1500)
        chk(tag+'second version published with the renamed phase',M.PD(RECS[rid])['phases'][0]['name']=='Review (renamed)')
        pg.evaluate("location.hash=%r"%route);pg.wait_for_selector('#phpanel')
        pg.locator('[data-act=hist-rollback][data-v="1"]').first.click();confirm(pg,1500)
        chk(tag+'rollback to v1 restores the original phase name publicly; history kept',M.PD(RECS[rid])['phases'][0]['name']=='Review' and len([v for v in M.ST['versions'] if v['record_id']==rid and v['state']=='published'])>=3)
        # remove the private file entirely
        pg.evaluate("location.hash=%r"%route);pg.wait_for_selector('#phpanel');pg.locator('[data-act=doc-remove][data-id="%s"]'%mi).first.click();confirm(pg,1200)
        chk(tag+'removing a file deletes it and its phase link',mi not in M.ST['documents'] and mi not in json.dumps(RECS[rid]['data']))
        chk(tag+'record text fields untouched by the lifecycle work',h(RECS[rid])==PRE[rid])
    # backup + restore over the whole set
    pg.goto(base+'/#/admin/backup');pg.wait_for_selector('[data-act="bk-download"]')
    with pg.expect_download() as dl:pg.click('[data-act="bk-download"]')
    zp=os.path.join(HERE,'_cr01_backup.zip');dl.value.save_as(zp)
    before={i:json.dumps(RECS[i]['data'],sort_keys=True) for i,_ in LAB};snaps={i:json.dumps(M.PD(RECS[i]),sort_keys=True) for i,_ in LAB}
    for i,_ in LAB:RECS[i]['data']['phases']=[]
    for i,_ in LAB:
        M.ST['published'].pop(i,None) if isinstance(M.ST.get('published'),dict) else None
    pg.goto('about:blank');pg.goto(base+'/#/admin/backup');pg.wait_for_timeout(1500);pg.wait_for_selector('#upbak');pg.set_input_files('#upbak',{'name':'b.zip','mimeType':'application/zip','buffer':open(zp,'rb').read()});pg.wait_for_selector('#dlgbtns [data-b="1"]');pg.click('#dlgbtns [data-b="1"]');pg.wait_for_selector('text=Restored 48 record',timeout=15000);pg.wait_for_timeout(800)
    RECS=M.ST['records']
    chk('Backup/restore returns phases, documents and public snapshots of all five records',all(json.dumps(RECS[i]['data'],sort_keys=True)==before[i] and json.dumps(M.PD(RECS[i]),sort_keys=True)==snaps[i] for i,_ in LAB))
    os.remove(zp)
    chk('48-record baseline intact; no top-level record added',set(RECS)==BASE_IDS)
    chk('No page errors',not errs,errs[:2])
    b.close()
json.dump(res,open(os.environ.get('MPU_RESULTS') or os.path.join(HERE,'cr01_results.json'),'w'),indent=1)
print('\n%d checks, %d failed'%(len(res),len(fails)),fails if fails else '')
sys.exit(1 if fails else 0)
