import os,sys,json,shutil,re,zipfile,io
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sys.argv=sys.argv[:1]
import mock_supabase as M
TMO=int(__import__('os').environ.get('MPU_TIMEOUT_MS','9000'))  # CI raises this for slower engines (WebKit on shared runners)
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__));SITE=os.path.join(HERE,'site_adm')
shutil.rmtree(SITE,ignore_errors=True);os.makedirs(SITE)
WP=os.path.abspath(os.path.join(HERE,'..','..'))
for n in('assets','assets-optimized','vendor'):
    src=os.path.join(os.environ.get('MPU_BASE') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','base'),n)
    if os.path.exists(src):os.symlink(src,os.path.join(SITE,n))
shutil.copy(os.path.join(HERE,'..','MPU_Prototype_V4_9_staging.html'),os.path.join(SITE,'index.html'))
shutil.copy(os.path.join(HERE,'..','mpu-backend.js'),os.path.join(SITE,'mpu-backend.js'))
srv=M.start(SITE);base=f'http://127.0.0.1:{srv.server_address[1]}'
open(os.path.join(SITE,'mpu-config.js'),'w').write("window.MPU_CONFIG={url:'%s',key:'%s'};"%(base,M.KEY))

res=[];fails=[]
def chk(n,ok,info=''):
    res.append({'check':n,'pass':bool(ok),'info':str(info)[:300]});print(('PASS ' if ok else 'FAIL ')+n,'' if ok else info)
    if not ok:fails.append(n)
def pdf(t):return ("%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R>>\n%QA "+t+"\n%%EOF").encode()
"""ADM readiness on the MOCK (browser flow, throw-away state). Live Supabase acceptance is Codex's step."""
BASE_IDS=set(M.ST['records']);TITLES={k:v['data']['title'] for k,v in M.ST['records'].items()}
chk('mock seeded with 48 baseline records (47 from 003 + C02 from 017)',len(BASE_IDS)==48 and 'C02' in BASE_IDS,len(BASE_IDS))
with sync_playwright() as p:
    b=getattr(p,os.environ.get('MPU_BROWSER','chromium')).launch();ctx=b.new_context(viewport={'width':1280,'height':900});pg=ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(base+'/#/admin');pg.wait_for_selector('#lg_email')
    pg.fill('#lg_email','qa-owner@example.test');pg.fill('#lg_pw','correct-horse');pg.click('button[type=submit]');pg.wait_for_selector('#lg_code')
    pg.fill('#lg_code','123456');pg.click('button[type=submit]');pg.wait_for_selector('text=Dashboard',timeout=8000)
    # ADM-01/02: every baseline project selectable, edit form loaded with the baseline title and the phase panel
    ok=[];bad=[]
    for i in range(1,26):
        pid='P%02d'%i
        pg.evaluate("location.hash='#/admin/projects/%s'"%pid.lower());pg.wait_for_selector('#f_title',timeout=5000)
        (ok if pg.input_value('#f_title')==TITLES[pid] and pg.locator('#phpanel').count()==1 else bad).append(pid)
    chk('ADM-01/02: all 25 projects open in the editor with their baseline title and a phase panel',len(ok)==25,bad)
    # ADM-03: edit + phases + PDF on an existing project (mock state is throw-away; live acceptance uses an isolated copy)
    pg.evaluate("location.hash='#/admin/projects/p07'");pg.wait_for_selector('#f_title')
    pg.fill('#f_overview','ADM readiness edit');pg.click('[data-act=ph-add]');pg.locator('[data-ph="0"]').fill('Initiate')
    pg.set_input_files('#phup0',{'name':'charter.pdf','mimeType':'application/pdf','buffer':pdf('adm')});pg.wait_for_function("DOCS&&Object.values(DOCS).some(d=>d.name.startsWith('charter'))")
    pg.click('[data-act=save]');pg.wait_for_timeout(800)
    r=M.ST['records']['P07'];ph=r['data'].get('phases') or []
    chk('ADM-03/05/06: P07 edited, phase added and a PDF attached through the editor',r['data']['overview']=='ADM readiness edit' and len(ph)==1 and len(ph[0]['docs'])==1,r['data'].get('phases'))
    chk('ADM-06: PDF stored private, unpublished',all(M.ST['documents'][i]['classification']=='private' and not M.ST['documents'][i]['published'] for i in ph[0]['docs']))
    pg.reload();pg.wait_for_selector('#f_title',timeout=8000)
    chk('ADM-09: edit and phase persist after refresh',pg.input_value('#f_overview')=='ADM readiness edit' and pg.locator('[data-ph="0"]').input_value()=='Initiate')
    # C02 hackathon editable, stays Draft
    for route in ('challenges/c02','challenges/t-dfdb'):
        pg.evaluate("location.hash='#/admin/%s'"%route);pg.wait_for_timeout(600)
        if pg.locator('#f_title').count():break
    chk('C02 hackathon opens in the editor (Draft)',pg.locator('#f_title').count()==1 and pg.input_value('#f_title')==TITLES['C02'] and M.ST['records']['C02']['status']=='draft',route)
    pg.fill('#f_title','Synthetic Hackathon (edited)');pg.click('[data-act=save]');pg.wait_for_timeout(700)
    chk('C02 edit saved and still Draft',M.ST['records']['C02']['data']['title'].endswith('(edited)') and M.ST['records']['C02']['status']=='draft')
    # review page coverage
    pg.evaluate("location.hash='#/admin/review'");pg.wait_for_selector('main table');t=pg.inner_text('main')
    chk('owner review: 48 of 48 baseline records loaded, none missing',('48 of 48' in t) and 'none missing' in t.lower() and '2 challenges' in t,t[:200])
    # untouched records
    others=[k for k in BASE_IDS if k not in('P07','C02')]
    chk('other 46 baseline records untouched',all(M.ST['records'][k]['data']['title']==TITLES[k] for k in others) and all(M.ST['records'][k]['status']=='draft' for k in BASE_IDS))
    chk('Course K01 and Book B01 remain Draft',M.ST['records']['K01']['status']=='draft' and M.ST['records']['B01']['status']=='draft')
    chk('no page errors',not errs,errs[:2])
    b.close()
json.dump(res,open(os.path.join(HERE,'adm_readiness_results.json'),'w'),indent=1)
print('FAILS:',fails if fails else 'none',len(res),'checks')
