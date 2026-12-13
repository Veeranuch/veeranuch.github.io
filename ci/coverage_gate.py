#!/usr/bin/env python3
"""Requirement report + merge gate. Status per requirement ID: PASS / FAIL / BLOCKED / NOT RUN.
 PASS = executed and every check passed.  FAIL = executed, something failed.  BLOCKED = could not execute (a prerequisite job failed/was skipped/produced no result).
 NOT RUN = deliberately outside this suite (needs private data, not implemented, live Supabase, physical device). NOT RUN is never counted as PASS.
Exit code 1 if any requirement is FAIL or BLOCKED (so the workflow, and a required status check, fails).
Usage: coverage_gate.py RESULTS_DIR SUITE   (env R_GUARD/R_DB/R_UI = job results from the workflow)"""
import glob,json,os,re,sys
R,SUITE=sys.argv[1],sys.argv[2]
JOB={'guard':os.environ.get('R_GUARD','success'),'db':os.environ.get('R_DB','success'),'ui':os.environ.get('R_UI','success')}
rows=[]
def add(rid,name,status,detail=''):rows.append((rid,name,status,detail))
def blocked(job):return JOB[job] in('skipped','cancelled')
db=''.join(open(f).read() for f in glob.glob(R+'/db-results/*.out'))
def db_status(cond,rid,name,detail):
    if blocked('db') or (not db and JOB['db']!='failure'):add(rid,name,'BLOCKED','database job did not produce results (%s)'%JOB['db'])
    else:add(rid,name,'PASS' if cond else 'FAIL',detail)
n_pass=db.count('PASS');n_fail=db.count('FAIL')
sec=sum(1 for l in db.splitlines() if re.search(r'PASS [A-L]\d?:',l))
add('SEC-GUARD','No credentials / owner data / artwork / backups in repo or artifacts','PASS' if JOB['guard']=='success' else ('BLOCKED' if blocked('guard') else 'FAIL'),'guard job: '+JOB['guard'])
add('SEC-OWNER-PHRASES','Owner-content screening of every text file and generated HTML against the out-of-repo denylist','PASS' if (os.environ.get('DENYLIST_SUPPLIED')=='true' and JOB['guard']=='success') else 'NOT RUN','denylist secret supplied to the guard' if os.environ.get('DENYLIST_SUPPLIED')=='true' else 'MPU_CONTENT_DENYLIST_B64 secret not set: only structural/secret/e-mail/synthetic-DATA checks ran in CI (owner-phrase scan run locally before push)')
db_status(sec>=18 and not n_fail,'UAT08-03 (DB)','Publication security, draft filtering, independent publish/unpublish, rollback, backup/restore (SQL)','%d security blocks PASS, %d FAIL'%(sec,n_fail))
db_status('PASS master data integrity (48 records)' in db,'MD-01','Master data integrity: 48 records, unique ids/slugs, all draft, no snapshots, whitelist','')
engines=('chromium','firefox','webkit');ui={}
def load(b,name):
    j=R+'/ui-results-%s/%s_%s.json'%(b,name,b);return json.load(open(j)) if os.path.exists(j) else None
def ui_area(rid,name,suite,tag,minchecks=1):
    st=[];det=[]
    for b in engines:
        res=load(b,suite)
        if res is None:st.append('BLOCKED' if JOB['ui']!='failure' or not os.path.isdir(R+'/ui-results-'+b) else 'FAIL');det.append(b+': no result file');continue
        sel=[x for x in res if re.search(tag,x['check'])]
        if len(sel)<minchecks:st.append('FAIL');det.append('%s: only %d matching checks'%(b,len(sel)));continue
        f=[x for x in sel if not x['pass']];st.append('FAIL' if f else 'PASS');det.append('%s %d/%d'%(b,len(sel)-len(f),len(sel)))
    s_='FAIL' if 'FAIL' in st else ('BLOCKED' if 'BLOCKED' in st else 'PASS')
    add(rid,name,s_,'; '.join(det))
ui_area('UAT08-01','Episode data structure (id, number incl. Special, title, artwork, description, URL, order, status, persistence)','uat08_test',r'UAT08-01|admin |persistence|artwork replacement',20)
ui_area('UAT08-02','Series Detail rendering (vertical list, uncropped artwork, Read on LinkedIn, hidden empty sections, responsive)','uat08_test',r'UAT08-02',10)
ui_area('UAT08-03','Episode publication security in the browser/REST/Storage (draft filtering, unpublish, backup/restore)','uat08_test',r'UAT08-03|backup|restore',15)
ui_area('UAT08-DOC','Episode supporting documents: several PDFs per episode, PDF.js without download/print, document-level filtering, replace/remove, persistence, backup/restore','uat08_pdf_test',r'.',28)
ui_area('CR-01','My Lab shared lifecycle & deliverables on S01, S02, C01, C02, G01: phases (names, descriptions, order), PDFs + HTTPS links, preview/replace/remove, publish security, rollback, backup/restore','cr01_test',r'.',90)
ui_area('BR-MOBILE','Mobile widths 320 / 390 / 430 px (three engines)','uat08_test',r'mobile (320|390|430)',3)
ui_area('QA1-SAVE','QA.1 save path: Profile (singleton) Save draft completes without script error and reaches the backend','rc2_profile_save_test',r'.',2)
# ADM-01..11 + DB-level CR-01
for b in engines:
    pth=R+'/ui-results-%s/adm_readiness_test_%s.log'%(b,b)
    if not os.path.exists(pth):add('ADM-01..11 (%s)'%b,'Admin data readiness checklist','BLOCKED' if JOB['ui']!='failure' else 'FAIL','no log');continue
    t=open(pth).read();m=re.search(r'FAILS: none\s+(\d+) checks',t);add('ADM-01..11 (%s)'%b,'Admin data readiness checklist (48 records, editable, Draft, reconcile)','PASS' if m and int(m.group(1))>=11 else 'FAIL',(m.group(0) if m else t[-120:]).replace('\n',' '))
k=len(re.findall(r'PASS K',db));db_status(k>=8 and not n_fail,'CR-01 (DB)','Shared lifecycle server side: whitelist for the 4 kinds, per-document filtering, phase allow-list, unpublish propagation, rollback, backup/restore (SQL)','%d K blocks PASS'%k)
if SUITE=='full-private':
    for b in engines:
        p=R+'/ui-results-%s/summary.txt'%b
        s=open(p).read() if os.path.exists(p) else ''
        ok=bool(s) and 'SKIPPED' not in s and all(l.endswith('exit=0') for l in s.strip().splitlines())
        add('REG-ALL ('+b+')','All legacy regression suites + ADM-01..11 + artwork reconcile','PASS' if ok else ('BLOCKED' if not s else 'FAIL'),s.replace('\n','; '))
else:
    add('REG-ALL','Legacy regression suites (uat97/uat/uat96/uat13/flow/flow_storage/uat16/uat17/ux01) on the REAL owner baseline; ADM-01..11 above ran on the synthetic baseline','NOT RUN','need owner baseline: run mpu-qa-private.yml in the PRIVATE repo')
add('LIVE-SEC','Live Supabase RLS / Storage policies / MFA','NOT RUN','Codex independent live validation (never in CI)')
add('DEVICE','Physical devices, Safari, Edge, visual sign-off','NOT RUN','Owner UAT (Firefox/WebKit above are Playwright engines)')
print('### MPU automated QA - suite `%s`\n\n| Requirement | Area | Status | Detail |\n|---|---|---|---|'%SUITE)
for rid,name,s,d in rows:print('| %s | %s | **%s** | %s |'%(rid,name,s,d.replace('|','/')))
cnt={k:sum(1 for r in rows if r[2]==k) for k in('PASS','FAIL','BLOCKED','NOT RUN')};print('\nTotals: '+', '.join('%s %d'%(k,v) for k,v in cnt.items()))
sys.exit(1 if cnt['FAIL'] or cnt['BLOCKED'] else 0)
