"""UAT-13 Project Document Library by Phase: isolated QA project (new record created by the test; the 48 baseline records are never touched)."""
import os,sys,json,shutil,re,zipfile,io
TMO=int(__import__('os').environ.get('MPU_TIMEOUT_MS','9000'))  # CI raises this for slower engines (WebKit on shared runners)
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sys.argv=sys.argv[:1]
import mock_supabase as M
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__));SITE=os.path.join(HERE,'site_rc2prof')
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
def pdf(txt):
    body=f"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R>>\n%QA {txt}\n%%EOF\n"
    return body.encode()
BASE_IDS=set(M.ST['records'])
BASE_SNAP=json.dumps({k:v['data'] for k,v in M.ST['records'].items()},sort_keys=True)

def login(pg):
    pg.goto(base+'/#/admin');pg.wait_for_selector('#lg_email')
    pg.fill('#lg_email','qa-owner@example.test');pg.fill('#lg_pw','correct-horse');pg.click('button[type=submit]');pg.wait_for_selector('#lg_code')
    pg.fill('#lg_code','123456');pg.click('button[type=submit]');pg.wait_for_selector('text=Dashboard',timeout=8000)
with sync_playwright() as p:
    b=getattr(p,os.environ.get('MPU_BROWSER','chromium')).launch();pg=b.new_context(viewport={'width':1280,'height':900}).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    login(pg);pg.goto(base+'/#/admin/profile');pg.wait_for_selector('[data-act=save]')
    pg.fill('textarea','RC2 profile save probe');pg.click('[data-act=save]');pg.wait_for_timeout(1500)
    chk('Profile (singleton) Save draft raises no script error',not errs,errs)
    chk('Profile change reaches the backend',any('RC2 profile save probe' in json.dumps(r.get('data',{})) for r in M.ST['records'].values()),'')
    b.close()
json.dump(res,open(os.environ.get('MPU_RESULTS','rc2_profile.json'),'w'))
sys.exit(1 if fails else 0)
