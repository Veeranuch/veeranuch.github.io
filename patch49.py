import os
"""V4.8.1 -> V4.9 staging build (backend wiring). Usage: python3 patch49.py in.html glue.js out.html
Only adds the sign-in/TOTP screen, persistence hooks and an audit view. Public pages, layout, artwork and animation are untouched.
Without mpu-config.js the build behaves exactly like V4.8.1 (demo mode)."""
import sys
src,glue,dst=sys.argv[1:4]
s=open(src,encoding='utf-8').read();G=open(glue,encoding='utf-8').read()
def rep(old,new,count=1):
    global s
    assert s.count(old)==count,(old[:70],s.count(old));s=s.replace(old,new)
rep('<dialog id="dlg" aria-labelledby="dlgt"></dialog>\n<script>\n"use strict";',
    '<dialog id="dlg" aria-labelledby="dlgt"></dialog>\n<script src="mpu-config.js" onerror="void 0"></script>\n<script src="mpu-backend.js"></script>\n<script>\n"use strict";')
# login / banner / badge
rep("function adminLogin(){","function adminLogin(){if(MB.on)return MB.login();return adminLoginDemo()}\nfunction adminLoginDemo(){")
rep('<span class="badge no">Demo</span>',"${MB.on?'<span class=\"badge ok\">Staging</span>':'<span class=\"badge no\">Demo</span>'}")
rep('<div class="admwarn" role="note">DEMONSTRATION ONLY · no authentication is performed · content and uploads exist only in this browser tab and disappear on reload · browser storage is not secure or permanent</div>',
    '${MB.on?MB.banner():\'<div class="admwarn" role="note">DEMONSTRATION ONLY · no authentication is performed · content and uploads exist only in this browser tab and disappear on reload · browser storage is not secure or permanent</div>\'}')
rep("document.title='MPU Admin (demo)'","document.title=MB.on?'MPU Admin':'MPU Admin (demo)'")
rep(" if(!ADMIN.in)return adminLogin();\n if(p[1]&&p[2]&&SCHEMA[p[1]])",
    " if(!ADMIN.in)return adminLogin();\n if(MB.on){if(p[1]==='backup'||p[1]==='import')return admShell(p[1],p[1]==='backup'?'Backup & restore':'Import verified data',MB.notYet(p[1]));if(p[1]==='architecture')return MB.arch()}\n if(p[1]&&p[2]&&SCHEMA[p[1]])")
rep("function adminAudit(){","function adminAudit(){if(MB.on)return MB.auditPage();return adminAuditDemo()}\nfunction adminAuditDemo(){")
# glue + ACT
rep("/* ---------- action wiring ---------- */",G+"\n/* ---------- action wiring ---------- */")
rep("const ACT={\n mode(){","const ACT={\n ...MBACT,\n mode(){")
rep(" signout(){ADMIN.in=false;"," signout(){if(MB.on){MB.out();return}ADMIN.in=false;")
# persistence hooks
rep("ADMIN.msgs=[];ADMIN.errors=[];ADMIN.flash='Saved'+(r.pending?' as a new draft version. The published version stays live until you publish it.':r.status==='draft'?' as draft.':'.');return r}",
    "ADMIN.msgs=[];ADMIN.errors=[];ADMIN.flash='Saved'+(r.pending?' as a new draft version. The published version stays live until you publish it.':r.status==='draft'?' as draft.':'.');MB.afterSave(E.c,r);return r}")
rep("fn:()=>{r.status='published';r.pending=false;","fn:()=>MB.run('Publishing',()=>MB.publish(c,r),()=>{r.status='published';r.pending=false;")
rep("alog('Published “'+r.title+'” as v'+r.ver);render()}}]);","alog('Published “'+r.title+'” as v'+r.ver);render()})}]);")
rep("fn:()=>{r.status='unpublished';r.live=null;","fn:()=>MB.run('Unpublishing',()=>MB.unpublish(r),()=>{r.status='unpublished';r.live=null;")
rep("alog('Unpublished “'+r.title+'”');render()}}])}","alog('Unpublished “'+r.title+'”');render()})}])}")
rep("fn:()=>{STORE[c]=STORE[c].filter(x=>x.id!==id);","fn:()=>MB.run('Deleting',()=>MB.remove(c,r),()=>{STORE[c]=STORE[c].filter(x=>x.id!==id);")
rep("location.hash='#/admin/'+c;render()}}])}","location.hash='#/admin/'+c;render()})}])}")
rep("fn:()=>{Object.assign(r,clone(H.snap),{id:r.id,slug:r.slug,status:'published',ver:r.ver,updated:nowS()});r.pending=false;",
    "fn:()=>MB.run('Rolling back',()=>MB.rollback(c,r,H),()=>{Object.assign(r,clone(H.snap),{id:r.id,slug:r.slug,status:'published',ver:r.ver,updated:nowS()});r.pending=false;")
rep("ADMIN.flash='Rolled back: v'+H.v+' is live again as v'+r.ver+'.';render()}}]);","ADMIN.flash='Rolled back: v'+H.v+' is live again as v'+r.ver+'.';render()})}]);")
rep("ADMIN.flash='Version v'+H.v+' restored as a draft. It is not public until you publish it.';render()","ADMIN.flash='Version v'+H.v+' restored as a draft. It is not public until you publish it.';MB.afterSave(c,r);render()")
# ---- WP2-01: no embedded prototype/draft data in the connected build ----
import json as _j,re as _re
L=s.split('\n');keep=[];dropped=0
for ln in L:
    if ln.startswith('const DATA={'):
        d=_j.loads(ln[len('const DATA='):].rstrip().rstrip(';'))
        ln='const DATA='+_j.dumps({"experience":{"industries":d["experience"]["industries"],"projects":[]},"content":{"courses":[],"books":[],"series":[]},"about":{"name":"","certification":"","summary":"","tools_resume":[],"career":[],"education":[]}})+';'
    elif ln.startswith(('DATA.experience.projects.forEach',"STORE.solutions.push(blank({id:'S01'","STORE.challenges.push(blank({id:'C01'","STORE.games.push(blank({id:'G01'",'DATA.content.courses.forEach','DATA.content.books.forEach','DATA.content.series.forEach','DATA.about.career.forEach','DATA.about.education.forEach')):
        dropped+=1;continue
    elif ln.startswith('const PROFILE=blank({'):
        ln="const PROFILE=blank({id:'PROFILE',title:'',certification:'',summary:'',tools:''});"
    elif ln.startswith('const GAPS=['):ln='const GAPS=[];'
    elif ln.startswith('const CONFLICTS=['):ln='const CONFLICTS=[];'
    elif ln.startswith('const SEED_PREVIEW='):ln='const SEED_PREVIEW=null;'
    elif ln.startswith('window.__seed=(function(){'):ln='ADMIN.since=0;'
    keep.append(ln)
assert dropped==9,dropped
s='\n'.join(keep)
# ---- WP2-04: fail closed when the backend configuration is missing ----
rep("function render(){","function render(){if(!MB.on)return MB.failClosed();if(!ADMIN.in)MODE='public';")
# ---- UAT-01: all four Gallery portals appear together and are clickable at once (no sequential reveal) ----
rep('decoding="async" loading="lazy"></span>`};','decoding="async" loading="${kind===\'portal\'?\'eager\':\'lazy\'}"></span>`};')
rep(".portal:hover,.portal:focus-visible{transform:translateY(-6px)}",".portal:hover,.portal:focus-visible{transform:translateY(-6px)}\n.gal.page{animation:none}.portals.wait .slot img{visibility:hidden}")
rep("app.innerHTML=h;\n if(room==='preview'","app.innerHTML=h;if(room==='gallery')syncPortals();\n if(room==='preview'")
rep("g.classList.add('open');const rm=","g.classList.add('open');preloadPortals();const rm=")
rep("addEventListener('hashchange',onHash);render();","""/* UAT-01: portal artwork is fetched while the doors open, and the four images are revealed in the same frame (links are live immediately) */
function preloadPortals(){try{ROOMS.forEach(r=>{const i=new Image();i.src=AB+'portal-'+PF[r.k]+'.'+EXT[0]})}catch(e){}}
function syncPortals(){const nav=document.querySelector('.portals');if(!nav)return;const imgs=[...nav.querySelectorAll('.slot img')];if(imgs.every(im=>im.complete&&im.naturalWidth))return;
 nav.classList.add('wait');let done=false;const show=()=>{if(done)return;done=true;nav.classList.remove('wait')};
 Promise.all(imgs.map(im=>(im.complete&&im.naturalWidth)?0:new Promise(r=>{im.addEventListener('load',r,{once:true});im.addEventListener('error',r,{once:true})}))).then(show);setTimeout(show,12000)}
addEventListener('hashchange',onHash);render();""")
# ---- documents / backup (WP2 part 2) ----
rep("function nextDocId(){","function nextDocId(){if(MB.on)return crypto.randomUUID();")
rep("alog('Replaced file '+d.name)}","alog('Replaced file '+d.name);MB.docUp(d,f,false,c.mime)}")
rep("alog('Uploaded file '+DOCS[id].name);\n","alog('Uploaded file '+DOCS[id].name);MB.docUp(DOCS[id],f,true,c.mime);\n")
rep("function docPreview(id){const d=DOCS[id];if(!d)return;","function docPreview(id){const d=DOCS[id];if(!d)return;if(MB.on&&!d.url&&d.sp){MB.ensure(d).then(()=>docPreview(id)).catch(e=>MB.fail('Opening the file',e));return}")
rep("{label:'Remove',cls:'dngb',fn:()=>{Object.keys(SCHEMA).forEach(c=>allRecs(c).forEach(r=>{r.docs=","{label:'Remove',cls:'dngb',fn:()=>MB.run('Removing file',()=>MB.docRemove(d,L),()=>{Object.keys(SCHEMA).forEach(c=>allRecs(c).forEach(r=>{r.docs=")
rep("delete DOCS[id];alog('Removed file '+d.name);render()}}])}","delete DOCS[id];alog('Removed file '+d.name);render()})}])}")
rep("fn:()=>{d.live={url:d.url,name:d.name,size:d.size,kind:d.kind,version:d.version,sanitized:!!d.sanitized};d.status='published';d.pending=false;d.updated=nowS();pushH(d,'Published file v'+d.version,d.live);alog('Published file '+d.name+' (file v'+d.version+')');render()}}]);",
    "fn:()=>MB.run('Publishing file',()=>MB.docPublish(d),()=>{d.live={url:MB.pubUrl(d),name:d.name,size:d.size,kind:d.kind,version:d.version,sanitized:!!d.sanitized};d.status='published';d.pending=false;d.updated=nowS();pushH(d,'Published file v'+d.version,d.live);alog('Published file '+d.name+' (file v'+d.version+')');render()})}]);")
rep(" docunpub(b){const d=DOCS[b.dataset.id];d.status='unpublished';d.live=null;d.pending=false;d.updated=nowS();pushH(d,'Unpublished');alog('Unpublished file '+d.name);render()},",
    " docunpub(b){const d=DOCS[b.dataset.id];MB.run('Unpublishing file',()=>MB.docUnpublish(d),()=>{d.status='unpublished';d.live=null;d.pending=false;d.updated=nowS();pushH(d,'Unpublished');alog('Unpublished file '+d.name);render()})},")
rep("x.snap&&!(d.live&&x.v===d.ver)?`<button class=\"chip\" data-act=\"doc-rollback\"","x.snap&&!MB.on&&!(d.live&&x.v===d.ver)?`<button class=\"chip\" data-act=\"doc-rollback\"")
rep("d.sanitized=t.checked;if(d.live)d.pending=true;","d.sanitized=t.checked;if(d.live)d.pending=true;MB.docSan(d);")
rep("(d.live?' The public label changes when you publish the new version.':'')","(d.live?(MB.on?' The public label changes immediately.':' The public label changes when you publish the new version.'):'')")
rep("d.vis=t.value;let m='';","const wasPub=d.status==='published';d.vis=t.value;let m='';")
rep("alog('Classified '+d.name+' as '+d.vis);","alog('Classified '+d.name+' as '+d.vis);MB.docClass(d,wasPub&&d.vis!=='public');")
rep("else if(ds.bak&&t.files&&t.files[0])restoreBackup(t);","else if(ds.bak&&t.files&&t.files[0]){if(MB.on)MB.restoreFile(t);else restoreBackup(t)}")
rep("if(MB.on){if(p[1]==='backup'||p[1]==='import')return admShell(p[1],p[1]==='backup'?'Backup & restore':'Import verified data',MB.notYet(p[1]));",
    "if(MB.on){if(p[1]==='backup')return admShell('backup','Backup & restore',MB.backupPage());if(p[1]==='import')return admShell('import','Import verified data',MB.notYet('import'));")
rep("Files are held in this tab’s memory only. Every file","${MB.on?'Files are stored in Supabase Storage (private until published). ':'Files are held in this tab’s memory only. '}Every file")
# boot
rep("addEventListener('hashchange',onHash);render();",
    "addEventListener('hashchange',onHash);render();\nif(MB.on)MB.boot().catch(e=>{MB.stat('Could not load data: '+(e&&e.message||e),true)}).finally(()=>{if(/^#\\/./.test(location.hash)&&(ADMIN.in||!/^#\\/admin/.test(location.hash)))render()});")
rep("MPU V4.8.1 prototype","MPU V4.9.9 staging build")

# =====================================================================================
# V4.9.5 consolidated Owner UAT corrections (UAT-02 .. UAT-11). No database change.
# =====================================================================================
# --- UAT-11: no internal development/QA wording on public pages ---
import re as _re2
i0=s.index('<footer class="foot">');i1=s.index('</footer>',i0)+len('</footer>')
s=s[:i0]+"""<footer class="foot">${ADMIN.in?'MPU V4.9.9 staging build · owner view · images: '+(IMGSET==='optimized'?'optimized copies':'original files')+' · <a href="#/review">Register</a>':'© My Professional Universe'}</footer>"""+s[i1:]
rep("const modeBar=()=>MODE==='review'?","const modeBar=()=>!ADMIN.in?'':MODE==='review'?")
rep("""<p style="text-align:center;margin:18px 0 0;font-size:12px">${MODE==='review'?""","""${!ADMIN.in?'':`<p style="text-align:center;margin:18px 0 0;font-size:12px">${MODE==='review'?""")
rep("""<button class="lnk" data-act="mode">Switch to review view</button>'}</p></main>`;""","""<button class="lnk" data-act="mode">Switch to review view</button>'}</p>`}</main>`;""")
rep("room==='review'?reviewPage():(room==='preview'&&p[1]==='test')?previewPage('test')","room==='review'&&ADMIN.in?reviewPage():(room==='preview'&&p[1]==='test'&&ADMIN.in)?previewPage('test')")
rep("if(room==='preview'||(room==='doc'&&document.getElementById('viewer')))initViewer();","if((room==='preview'&&ADMIN.in)||(room==='doc'&&document.getElementById('viewer')))initViewer();")
rep("<p>The route does not exist in this prototype.</p>","<p>This page does not exist.</p>")
rep("This prototype needs JavaScript enabled.","This site needs JavaScript enabled.")
rep("They show “Artwork pending”. No image was invented. Owner / Eva to decide whether to add slots (proposed names below); the register stays at 58 until then.","They reuse approved artwork (Cement: the Construction industry image; P06–P25: the image of their project type, otherwise of their industry). No image was created, cropped or enlarged. A dedicated file with the proposed name below replaces the reused image automatically; an uploaded main image replaces both.")
# --- UAT-02/03/04/05: one artwork rule for every project view ---
rep("""data-b="${base}" data-i="0" alt="${esc(alt||'')}" decoding="async" loading="${kind==='portal'?'eager':'lazy'}"></span>`};""","""data-b="${base}" data-i="0"${fbA(base,rec)} alt="${esc(alt||'')}" decoding="async" loading="${kind==='portal'?'eager':'lazy'}"${kind==='portal'?' fetchpriority="high"':''}></span>`};""")
rep("if(i<ex.length){t.dataset.i=i;t.src=AB+t.dataset.b+'.'+ex[i]}else{t.hidden=true;","if(i<ex.length){t.dataset.i=i;t.src=AB+t.dataset.b+'.'+ex[i]}else if(nextFb(t)){}else{t.hidden=true;")
rep("ARTSEEN[artBase(c,r)]!==true)warn.push('No main image: no uploaded image and no packaged artwork file was found for this record'+(artBase(c,r)?' ('+artBase(c,r)+'.'+EXT.join(' / .')+')':'')+'; the public page will show a placeholder until artwork is supplied.');",
    "ARTSEEN[artBase(c,r)]!==true){const fb=fbOf(artBase(c,r)||'',r);warn.push(fb.length?'No dedicated artwork file for this record: the site will show approved artwork reused from its project type or industry ('+fb.join(', ')+'). Upload a main image to replace it.':'No main image: no uploaded image and no packaged artwork file was found for this record'+(artBase(c,r)?' ('+artBase(c,r)+'.'+EXT.join(' / .')+')':'')+'; the public page will show a placeholder until artwork is supplied.')}")
# --- UAT-08: several episodes per series, each with its own link and attached document ---
rep("['episodes','Articles / episodes (one per line)','list'],['url','Link (https://)','url']","['episodes','Articles / episodes (one per line)','list'],['url','Series link, for example LinkedIn (https://)','url']")
rep("""'<ul>'+L.map(l=>`<li>${esc(l)}</li>`).join('')+'</ul>';""","""'<ul>'+L.map(l=>`<li>${esc(l)}</li>`).join('')+'</ul>';""")
rep("""return '<ol class="stp">'+L.map((l,i)=>`<li><a href="${stepBase(coll,r)}/${i+1}"${sel===i+1?' aria-current="true"':''}>${esc(l)}</a></li>`).join('')+'</ol>'}""",
    """return '<ol class="stp">'+L.map((l,i)=>`<li><a href="${stepBase(coll,r)}/${i+1}"${sel===i+1?' aria-current="true"':''}>${esc(coll==='series'?epParse(l).t:l)}</a>${coll==='series'?epExtras(r,l):''}</li>`).join('')+'</ol>'}""")
rep("""<p style="font-size:18px">${esc(L[sel-1])}</p>""","""<p style="font-size:18px">${esc(coll==='series'?epParse(L[sel-1]).t:L[sel-1])}</p>${coll==='series'?epExtras(r,L[sel-1]):''}""")
rep("function fieldHTML(f,v){const[k,l,t]=f;const id='f_'+k;","function fieldHTML(f,v){const[k,l,t]=f;const id='f_'+k;if(k==='episodes')return epEditor(f,v);")
rep(" S.fields.forEach(f=>{const v=String(d[f[0]]||'').trim();if(f[2]==='url'&&v&&!isHttps(v))"," epValidate(c,d,er);S.fields.forEach(f=>{const v=String(d[f[0]]||'').trim();if(f[2]==='url'&&v&&!isHttps(v))")
rep("document.addEventListener('input',e=>{const f=e.target.dataset&&e.target.dataset.f;","document.addEventListener('input',e=>{if(e.target.dataset&&e.target.dataset.ep!==undefined){epSync();return}const f=e.target.dataset&&e.target.dataset.f;")
rep("document.addEventListener('keydown',e=>{if(!vst.on","document.addEventListener('change',e=>{if(e.target.dataset&&e.target.dataset.ep!==undefined)epSync()});\ndocument.addEventListener('keydown',e=>{if(!vst.on")
# --- UAT-09: artwork control in the editor ---
rep("""<button class="chip" data-act="img-main" data-id="${x.id}">Use as main image</button>`:''}""","""<button class="chip" data-act="img-main" data-id="${x.id}">Use as main image</button>`:''}${d.image===x.id?`<button class="chip" data-act="img-clear">Remove as main image</button>`:''}""")
rep("'img-main'(b){ADMIN.edit.data.image=b.dataset.id;ADMIN.edit.dirty=true;render()},","'img-main'(b){ADMIN.edit.data.image=b.dataset.id;ADMIN.edit.dirty=true;render()},\n 'img-clear'(){ADMIN.edit.data.image=null;ADMIN.edit.dirty=true;render()},\n 'ep-add'(){epSync();const E=ADMIN.edit;E.eps.push({t:'',u:'',d:''});E.dirty=true;render()},\n 'ep-del'(b){epSync();const E=ADMIN.edit;E.eps.splice(+b.dataset.i,1);epStore();E.dirty=true;render()},\n 'ep-up'(b){epSync();const E=ADMIN.edit,i=+b.dataset.i;if(i>0){[E.eps[i-1],E.eps[i]]=[E.eps[i],E.eps[i-1]];epStore();E.dirty=true}render()},\n 'ep-down'(b){epSync();const E=ADMIN.edit,i=+b.dataset.i;if(i<E.eps.length-1){[E.eps[i+1],E.eps[i]]=[E.eps[i],E.eps[i+1]];epStore();E.dirty=true}render()},")
rep(""" <div class="panel"><h2>Documents &amp; images</h2><p style="font-size:13.5px;color:var(--mute)">Uploaded files""",""" <div class="panel"><h2>Documents &amp; images</h2>${artLine(c,rec,d)}<p style="font-size:13.5px;color:var(--mute)">Uploaded files""")
rep("if(!ADMIN.in)MODE='public';","if(!ADMIN.in){MODE='public';window.__wasOut=1}else if(window.__wasOut){window.__wasOut=0;MODE='review'}")
rep("'img-clear'(){","'open-review'(b){MODE='review';location.hash=b.dataset.h},\n 'img-clear'(){")
# --- UAT-06/07/10: owner review page (all records, mapping, Digital Transformation check) ---
rep("if(s==='masters'){ADMIN.edit=null;return adminMasters()}","if(s==='masters'){ADMIN.edit=null;return adminMasters()}\n if(s==='review'){ADMIN.edit=null;return adminReview()}")
rep("""`<a href="#/admin/import"${active==='import'?' aria-current="page"':''}>Import verified data</a>`,""","""`<a href="#/admin/import"${active==='import'?' aria-current="page"':''}>Import verified data</a>`,`<a href="#/admin/review"${active==='review'?' aria-current="page"':''}>Owner review (all records)</a>`,""")
rep("if(room==='admin'){app.innerHTML=adminPage(p);","if(room==='admin'){app.innerHTML=adminPage(p);postAdmin();")
rep("/* UAT-01: portal artwork is fetched while the doors open","@@V495JS@@\n/* UAT-01: portal artwork is fetched while the doors open")
V495=r"""/* ============ V4.9.5 consolidated Owner UAT corrections ============ */
/* UAT-02/03/04/05: one artwork rule for every project view. Order: uploaded main image, the record's own file, then APPROVED artwork already in the set
   (project type image, then industry image). Cement has no approved image of its own, so it reuses the Construction image until a dedicated file is supplied. Nothing is created, cropped or enlarged. */
const REUSE={'industry-cement':['industry-construction']};
const lookS=(l,t)=>{const x=(MASTER[l]||[]).find(y=>y.t===t);return x?x.s:slug(t||'')};
function fbOf(base,rec){if(REUSE[base])return REUSE[base].slice();
 if(rec&&/^project-/.test(base)){const o=[];if(rec.project_type)o.push('type-'+lookS('type',rec.project_type));if(rec.industry)o.push('industry-'+lookS('industry',rec.industry));return o}
 return[]}
const fbA=(base,rec)=>{const f=fbOf(base,rec);return f.length?` data-fb="${f.join(' ')}"`:''};
function nextFb(t){const f=(t.dataset.fb||'').split(' ').filter(Boolean);if(!f.length)return false;const b=f.shift();t.dataset.fb=f.join(' ');t.dataset.b=b;t.dataset.i=0;if(t.parentElement)t.parentElement.dataset.reused=b;t.src=AB+b+'.'+EXT[0];return true}
function artResolve(c,r){return new Promise(res=>{if(imgOf(r))return res('Uploaded main image');const base=artBase(c,r);if(!base)return res('—');
 const chain=[base,...fbOf(base,r)];let k=0,i=0;const im=new Image();const step=()=>{if(k>=chain.length)return res(c==='courses'||c==='books'?'Cover artwork deferred (not supplied yet)':'No artwork (placeholder shown)');im.src=AB+chain[k]+'.'+EXT[i]};
 im.onload=()=>res(k===0?'Own artwork ('+chain[0]+')':'Reused approved artwork ('+chain[k]+')');im.onerror=()=>{i++;if(i>=EXT.length){i=0;k++}step()};step()})}
function postAdmin(){document.querySelectorAll('[data-art]').forEach(el=>{const[c,id]=el.dataset.art.split(':');const r=allRecs(c).find(x=>x.id===id);if(!r){el.textContent='—';return}artResolve(c,r).then(t=>{el.textContent=t})})}
const artLine=(c,rec,d)=>(['projects','solutions','challenges','games','courses','books','series'].includes(c)&&rec)?`<p style="font-size:13.5px"><b>Artwork now shown:</b> <span data-art="${c}:${rec.id}">checking…</span>${d.image&&d.image!==rec.image?' (a newly chosen main image applies after you save)':''}</p>`:'';
/* UAT-08: episodes. Each line of the list is: Title | https link (optional) | doc:ID of a file attached to the series (optional). Stored in the existing `episodes` field. */
const epParse=l=>{const a=String(l).split('|').map(x=>x.trim());let u='',d='';a.slice(1).forEach(x=>{if(/^doc:/i.test(x))d=x.slice(4).trim();else if(x)u=x});return{t:a[0]||'',u,d}};
const epStr=e=>[e.t,e.u,e.d?'doc:'+e.d:''].filter((x,i)=>i===0||x).join(' | ');
const epHost=u=>{try{return new URL(u).hostname.replace(/^www\./,'')}catch(e){return ''}};
function epExtras(r,l){const e=epParse(l),o=[];
 if(isHttps(e.u))o.push(`<a class="chip" href="${esc(e.u)}" rel="noopener noreferrer" target="_blank">${/(^|\.)linkedin\.com$|^lnkd\.in$/.test(epHost(e.u))?'Read on LinkedIn':'Open link'}</a>`);
 if(e.d&&(r.docs||[]).includes(e.d)){const d=DV(e.d);if(d&&docVis(d))o.push(`<a class="chip" href="#/doc/${d.id}">View document: ${esc(d.name)}</a>`)}
 return o.length?` <span class="epx">${o.join(' ')}</span>`:''}
function epValidate(c,d,er){if(c!=='series')return;lines(d.episodes).forEach((l,i)=>{const e=epParse(l),n='Episode '+(i+1)+': ';if(!e.t)er.push(n+'a title is required.');if(e.u&&!isHttps(e.u))er.push(n+'the link must start with https://');if(e.d&&!(d.docs||[]).includes(e.d))er.push(n+'the chosen document is not attached to this series.')})}
function epStore(){const E=ADMIN.edit;E.data.episodes=E.eps.filter(e=>e.t||e.u||e.d).map(epStr).join('\n')}
function epSync(){const E=ADMIN.edit;if(!E||!E.eps)return;const rows=[...document.querySelectorAll('.eprow')];if(!rows.length&&E.eps.length)return;
 E.eps=rows.map(r=>({t:r.querySelector('[data-ep=t]').value.trim(),u:r.querySelector('[data-ep=u]').value.trim(),d:r.querySelector('[data-ep=d]').value}));epStore();
 if(!E.dirty){E.dirty=true;const x=document.getElementById('dirty');if(x)x.hidden=false}}
function epEditor(f,v){const E=ADMIN.edit;if(!E.eps)E.eps=lines(v).map(epParse);const att=(E.data.docs||[]).map(i=>DOCS[i]).filter(Boolean);
 return `<div class="fld"><label>Articles / episodes</label><p class="na" style="font-size:13px;margin:0 0 6px">One row per episode: title, an optional https link (for example the LinkedIn post) and an optional document. Attach documents under “Documents &amp; images” first; they then appear in the document list.</p><div id="epbox">${E.eps.map((e,i)=>`<div class="eprow" style="display:grid;grid-template-columns:1fr;gap:6px;border:1px solid var(--line,#2a3a4d);border-radius:8px;padding:8px;margin-bottom:8px"><b style="font-size:13px">Episode ${i+1}</b><input data-ep="t" aria-label="Episode ${i+1} title" type="text" placeholder="Episode title" value="${esc(e.t)}"><input data-ep="u" aria-label="Episode ${i+1} link" type="text" inputmode="url" placeholder="https://www.linkedin.com/…" value="${esc(e.u)}"><select data-ep="d" aria-label="Episode ${i+1} document"><option value="">No document</option>${att.map(x=>`<option value="${x.id}"${x.id===e.d?' selected':''}>${esc(x.name)}</option>`).join('')}${e.d&&!att.some(x=>x.id===e.d)?`<option value="${esc(e.d)}" selected>(not attached)</option>`:''}</select><div class="row" style="margin:0"><button type="button" class="chip" data-act="ep-up" data-i="${i}"${i===0?' disabled':''}>↑ Up</button><button type="button" class="chip" data-act="ep-down" data-i="${i}"${i===E.eps.length-1?' disabled':''}>↓ Down</button><button type="button" class="chip dng" data-act="ep-del" data-i="${i}">Remove episode</button></div></div>`).join('')||'<p class="na">No episodes yet.</p>'}</div><button type="button" class="chip" data-act="ep-add">+ Add episode</button></div>`}
/* UAT-06/07/10: owner review of all baseline records, taxonomy reconciliation and Digital Transformation check. Read-only: it changes no data. */
const BASE48=[...Array.from({length:25},(_,i)=>'P'+String(i+1).padStart(2,'0')),'S01','S02','C01','G01','K01','B01','A01','A02','A03','A04',...Array.from({length:8},(_,i)=>'R0'+(i+1)),'E01','E02','E03','PROFILE','C02'];
function adminReview(){
 const rows=[];Object.keys(SCHEMA).forEach(c=>allRecs(c).forEach(r=>{if(r.id)rows.push([c,r])}));
 const have=new Set(rows.map(x=>x[1].id)),missing=BASE48.filter(i=>!have.has(i)),extra=rows.filter(x=>!BASE48.includes(x[1].id)).map(x=>x[1].id);
 const hasArt=c=>['projects','solutions','challenges','games','courses','books','series'].includes(c);
 const href=(c,r)=>c==='profile'?'#/about':PUBHREF[c](r);
 const P=STORE.projects,bad=(l,k)=>P.filter(p=>p[k]&&!MASTER[l].some(x=>x.t===p[k])),none=k=>P.filter(p=>!p[k]);
 const tab=(l,k,title)=>`<div class="tablewrap"><table><thead><tr><th>${title}</th><th>Projects</th><th>Which</th><th>Status</th></tr></thead><tbody>${MASTER[l].map(x=>{const u=P.filter(p=>p[k]===x.t);return `<tr><td>${esc(x.t)}</td><td>${u.length}</td><td>${u.map(p=>p.id).join(', ')||'—'}</td><td>${x.active?(u.length?'<span class="badge ok">In use</span>':'<span class="badge">No project mapped (hidden on the public site)</span>'):'<span class="badge no">Inactive</span>'}</td></tr>`}).join('')}</tbody></table></div>`;
 const tr=P.filter(p=>/transform/i.test([p.title,p.overview,p.lifecycle].join(' '))),dt=P.filter(p=>p.project_type==='Digital Transformation');
 return admShell('review','Owner review: all baseline records',`
 <div class="panel"><h2>Record coverage</h2><p><b>${BASE48.length-missing.length} of ${BASE48.length}</b> baseline records are loaded (25 projects, 2 solutions, 2 challenges, 1 game, 1 course, 1 book, 4 series, 8 career entries, 3 education entries, 1 profile).${missing.length?` <span class="badge no">Missing: ${missing.join(', ')}</span>`:' <span class="badge ok">None missing</span>'}${extra.length?` <span class="badge">Additional records: ${extra.join(', ')}</span>`:''}</p>
 <p style="font-size:13.5px;color:var(--mute)">This page only reads data. Nothing is published or changed here. “Open page” shows the record exactly as the site renders it in the owner view (drafts included).</p>
 <div class="tablewrap"><table><thead><tr><th>ID</th><th>Kind</th><th>Title</th><th>Status</th><th>Artwork</th><th>Files</th><th>Actions</th></tr></thead><tbody>${rows.map(([c,r])=>`<tr><td>${esc(r.id)}</td><td>${esc(SCHEMA[c].single)}</td><td>${esc(r.title||'(no title)')}</td><td>${aBadgeR(r)}</td><td>${hasArt(c)?`<span data-art="${c}:${r.id}">checking…</span>`:'—'}</td><td>${(r.docs||[]).length}</td><td class="acts"><button class="chip" data-act="open-review" data-h="${href(c,r)}">Open page</button><a class="chip" href="#/admin/${c==='profile'?'profile':c+'/'+rid(r)}">Edit</a></td></tr>`).join('')}</tbody></table></div></div>
 <div class="panel" style="margin-top:16px"><h2>Industry and Project Type reconciliation</h2><p>${P.length} projects: ${P.length-none('industry').length} have an industry and ${P.length-none('project_type').length} have a project type.
 ${bad('industry','industry').length+bad('type','project_type').length+none('industry').length+none('project_type').length?`<span class="badge no">Needs attention</span> ${[...bad('industry','industry').map(p=>p.id+' industry “'+p.industry+'” is not in the list'),...bad('type','project_type').map(p=>p.id+' type “'+p.project_type+'” is not in the list'),...none('industry').map(p=>p.id+' has no industry'),...none('project_type').map(p=>p.id+' has no project type')].map(esc).join('; ')}`:'<span class="badge ok">Every project uses an industry and a project type from the lists</span>'}</p>
 ${tab('industry','industry','Industry')}<div style="height:12px"></div>${tab('type','project_type','Project type')}</div>
 <div class="panel" style="margin-top:16px"><h2>Digital Transformation classification</h2><p>Projects classified as “Digital Transformation”: <b>${dt.length}</b>${dt.length?' ('+dt.map(p=>p.id).join(', ')+')':''}. Projects whose title or description mentions “transformation” and their current classification:</p>
 <div class="tablewrap"><table><thead><tr><th>ID</th><th>Project</th><th>Industry</th><th>Current project type</th></tr></thead><tbody>${tr.map(p=>`<tr><td>${esc(p.id)}</td><td>${esc(p.title)}</td><td>${esc(p.industry||'—')}</td><td>${esc(p.project_type||'—')}</td></tr>`).join('')||'<tr><td colspan="4" class="na">None.</td></tr>'}</tbody></table></div>
 <p style="font-size:13.5px;color:var(--mute)">The owner-approved baseline gives each project exactly one type and none of them is “Digital Transformation”. No project was reclassified. To reclassify one, change its Project type in its editor.</p></div>`);
}
"""
V495+=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'v496.js'),encoding='utf-8').read()
V495+=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'uat08.js'),encoding='utf-8').read()
s=s.replace('@@V495JS@@',V495)

# --- UAT-13 wiring ---
rep("${docsPanel(r)}</div>","${coll==='projects'?lifecyclePanel(r,coll):(LAB(coll)&&phasesOf(r).length?(lifecyclePanel(r,coll)||docsPanel(r)):docsPanel(r))}</div>")
rep(".portals.wait .slot img{visibility:hidden}",".portals.wait .slot img{visibility:hidden}\ndetails.ph{border:1px solid rgba(120,160,210,.35);border-radius:10px;margin:8px 0;padding:8px 12px;background:rgba(6,18,36,.35)}details.ph>summary{cursor:pointer;min-height:44px;display:flex;align-items:center;gap:10px;flex-wrap:wrap}.phl{list-style:none;margin:6px 0 0;padding:0}.phd{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:8px 0;border-top:1px solid rgba(120,160,210,.2)}.phase input[type=text],#phpanel td input[type=text]{width:100%}.phase .row input[type=text]{flex:1;min-width:160px}")
rep("${histPanel(c,rec)}\n","${LAB(c)?phasesEditor(d,c):''}\n ${histPanel(c,rec)}\n")
rep(" epValidate(c,d,er);"," epValidate(c,d,er);phValidate(c,d,er);")
rep("if(spec==='new'&&ADMIN.edit&&location.hash===ADMIN.edit.key){ADMIN.edit.data.docs.push(id);if(c.kind==='image'&&!ADMIN.edit.data.image)ADMIN.edit.data.image=id;ADMIN.edit.dirty=true}",
    "if((spec==='new'||spec.startsWith('phase:'))&&ADMIN.edit&&location.hash===ADMIN.edit.key){ADMIN.edit.data.docs.push(id);if(spec==='new'){if(c.kind==='image'&&!ADMIN.edit.data.image)ADMIN.edit.data.image=id}else{const ph=phE().find(q=>q.id===spec.slice(6));if(ph){ph.docs=ph.docs||[];ph.docs.push(id)}}ADMIN.edit.dirty=true}")
rep("d.name=dname(f.name);d.size=f.size;","d.fname=dname(f.name);d.size=f.size;")
rep(".forEach(r=>{r.docs=(r.docs||[]).filter(x=>x!==id);if(r.image===id)r.image=null}));if(ADMIN.edit){ADMIN.edit.data.docs=ADMIN.edit.data.docs.filter(x=>x!==id);",".forEach(r=>{r.docs=(r.docs||[]).filter(x=>x!==id);if(Array.isArray(r.phases))r.phases.forEach(p=>p.docs=(p.docs||[]).filter(x=>x!==id));if(r.image===id)r.image=null}));if(ADMIN.edit){ADMIN.edit.data.docs=ADMIN.edit.data.docs.filter(x=>x!==id);if(Array.isArray(ADMIN.edit.data.phases))ADMIN.edit.data.phases.forEach(p=>p.docs=(p.docs||[]).filter(x=>x!==id));")
rep("'doc-unlink'(b){const E=ADMIN.edit;E.data.docs=E.data.docs.filter(x=>x!==b.dataset.id);","'doc-unlink'(b){const E=ADMIN.edit;E.data.docs=E.data.docs.filter(x=>x!==b.dataset.id);if(Array.isArray(E.data.phases))E.data.phases.forEach(p=>p.docs=(p.docs||[]).filter(x=>x!==b.dataset.id));")
rep("'open-review'(b){","""'ph-add'(){phE().push({id:newPid(),name:'',docs:[]});phDirty();render()},
 'ph-del'(b){const P=phE(),i=+b.dataset.i,p=P[i];const n=(p.docs||[]).length;openDlg('Delete phase “'+esc(p.name||'Phase '+(i+1))+'”?',n?`<p>${n} document(s) stay attached to the project and appear under “not in a phase”. Files are not deleted.</p>`:'<p>The phase is empty.</p>',[{label:'Cancel'},{label:'Delete phase',cls:'dngb',fn:()=>{P.splice(i,1);phDirty();render()}}])},
 'ph-up'(b){const P=phE(),i=+b.dataset.i;if(i>0){[P[i-1],P[i]]=[P[i],P[i-1]];phDirty()}render()},
 'ph-down'(b){const P=phE(),i=+b.dataset.i;if(i<P.length-1){[P[i+1],P[i]]=[P[i],P[i+1]];phDirty()}render()},
 'pd-up'(b){const a=phE()[+b.dataset.p].docs,i=a.indexOf(b.dataset.id);if(i>0){[a[i-1],a[i]]=[a[i],a[i-1]];phDirty()}render()},
 'pd-down'(b){const a=phE()[+b.dataset.p].docs,i=a.indexOf(b.dataset.id);if(i>=0&&i<a.length-1){[a[i+1],a[i]]=[a[i],a[i+1]];phDirty()}render()},
 'open-review'(b){""")
rep("document.addEventListener('input',e=>{","""function phaseOfDoc(id){return Object.keys(SCHEMA).some(c=>allRecs(c).some(r=>phasesOf(r).some(p=>(p.docs||[]).includes(id))))}
document.addEventListener('input',e=>{const t0=e.target,ds=t0.dataset||{};if(ds.ph!==undefined&&ADMIN.edit){phE()[+ds.ph].name=t0.value;phDirty();return}if(ds.phd!==undefined&&ADMIN.edit){phE()[+ds.phd].desc=t0.value;phDirty();return}if((ds.dt||ds.dd)&&DOCS[ds.dt||ds.dd]){const d=DOCS[ds.dt||ds.dd];if(ds.dt)d.name=t0.value;else d.desc=t0.value;d.metaDirty=1;return}""")
rep("document.addEventListener('change',e=>{if(e.target.dataset&&e.target.dataset.ep!==undefined)epSync()});","""document.addEventListener('change',e=>{if(e.target.dataset&&e.target.dataset.ep!==undefined)epSync()});
document.addEventListener('change',e=>{const t0=e.target,ds=t0.dataset||{};
 if((ds.dt||ds.dd)&&DOCS[ds.dt||ds.dd]){const d=DOCS[ds.dt||ds.dd];if(!String(d.name||'').trim()){d.name='Untitled document';t0.value=d.name}d.metaDirty=0;alog('Edited file details '+d.name);MB.docMeta(d);return}
 if(ds.mv&&ADMIN.edit){const E=ADMIN.edit,P=phE(),id=ds.mv;P.forEach(p=>p.docs=(p.docs||[]).filter(x=>x!==id));if(t0.value&&t0.value!=='-'){const q=P.find(p=>p.id===t0.value);if(q){q.docs=q.docs||[];q.docs.push(id);phAttach(id)}}phDirty();render();return}
 });
""")
rep("const att=(d.docs||[]).map(i=>DOCS[i]).filter(Boolean);\n const fl=ADMIN.flash","const inPhase=new Set(LAB(c)&&Array.isArray(d.phases)?d.phases.flatMap(q=>q.docs||[]):[]);const att=(d.docs||[]).filter(i=>!inPhase.has(i)).map(i=>DOCS[i]).filter(Boolean);\n const fl=ADMIN.flash")
rep("Assumption: each line of the list is one '+w+' title. Real structure awaits owner data.","Each line of the list is one '+w+'. Series episodes can carry a link and an attached document.")

# ===== V4.9.6 owner decisions =====
rep("<p style=\"font-size:13.5px;color:var(--mute)\">The owner-approved baseline gives each project exactly one type and none of them is “Digital Transformation”. No project was reclassified. To reclassify one, change its Project type in its editor.</p></div>`);",
    "<p style=\"font-size:13.5px;color:var(--mute)\">Owner decision 2026-12-12: P12 is Digital Transformation; all other projects keep the approved baseline type. To change one, edit its Project type in its editor.</p></div>`);")
# a project is publishable even with unpublished/Private/Confidential files; only published Public files are ever shown
rep("block.push('Linked files must be classified Public before publishing (Private and Confidential files never go public): '+priv.map(d=>d.name+' ['+d.vis+']').join(', ')+'.')","warn.push('These linked files are not Public and are never shown to visitors, whatever the project status: '+priv.map(d=>d.name+' ['+d.vis+']').join(', ')+'.')")
# artwork override: a published Public image titled "Artwork - <slot>" replaces the packaged image of an industry / project type card
rep("const slot=(base,kind,alt,rec)=>{const d=imgOf(rec);","const slot=(base,kind,alt,rec)=>{const d=imgOf(rec)||artOv(base);")
rep("  else{const id=nextDocId();DOCS[id]={id,name:dname(f.name),","  else if(spec.startsWith('art:')){const base=spec.slice(4);if(c.kind!=='image'){ADMIN.msgs.push({ok:false,t:f.name+': artwork must be a PNG, JPG or WebP image.'});continue}\n   const old=artOvDoc(base);if(old){input.dataset.up='replace:'+old.id;await handleUploadOne(old,f,c);continue}\n   const id=nextDocId();DOCS[id]={id,name:'Artwork - '+base,kind:c.kind,size:f.size,url:URL.createObjectURL(f),status:'draft',vis:'public',version:1,updated:nowS()};MB.docUp(DOCS[id],f,true,c.mime);MB.docClass(DOCS[id],false);alog('Uploaded artwork '+base);ADMIN.msgs.push({ok:true,t:'Artwork for “'+base+'” uploaded as a draft. Press Publish below to show it on the site.'});}\n  else{const id=nextDocId();DOCS[id]={id,name:dname(f.name),")
rep("function adminMasters(){","""const artOvDoc=base=>Object.values(DOCS).find(d=>d.kind==='image'&&d.name==='Artwork - '+base);
function artOv(base){if(!/^(industry|type)-/.test(base))return null;const o=artOvDoc(base);if(!o)return null;const x=DV(o.id);if(!x||!docVis(x))return null;const u=x.url||(x.live&&x.live.url);return u?{url:u}:null}
async function handleUploadOne(d,f,c){if(!d.live&&d.url)URL.revokeObjectURL(d.url);d.url=URL.createObjectURL(f);d.missing=false;d.size=f.size;d.version=(d.version||1)+1;if(d.live)d.pending=true;else d.status='draft';d.updated=nowS();ADMIN.msgs.push({ok:true,t:'Artwork replaced (file version '+d.version+'). '+(d.live?'The published image stays live until you publish the new version.':'Publish it to show it on the site.')});alog('Replaced artwork '+d.name);MB.docUp(d,f,false,c.mime)}
function artPanel(){const row=(l,x)=>{const base=l+'-'+x.s,o=artOvDoc(base);return `<tr><td>${esc(x.t)}</td><td><div style="width:120px">${slot(base,'card','')}</div></td><td>${o?`Uploaded by you (${aBadgeR(o)})`:(REUSE[base]?'Approved '+REUSE[base][0].replace('industry-','')+' image (temporary)':'Packaged artwork')}</td><td class="acts"><label class="chip">${o?'Replace':'Upload'} artwork<input type="file" hidden data-up="art:${base}" accept=".png,.jpg,.jpeg,.webp"></label>${o?(o.status==='published'?`${o.pending?`<button class="chip" data-act="docpub" data-id="${o.id}">Publish new version</button>`:''}<button class="chip" data-act="docunpub" data-id="${o.id}">Unpublish</button>`:`<button class="chip" data-act="docpub" data-id="${o.id}">Publish</button>`)+`<button class="chip dng" data-act="doc-remove" data-id="${o.id}">Remove (back to default)</button>`:''}</td></tr>`};
 return `<div class="panel" style="margin-top:16px"><h2>Industry and project type artwork</h2><p style="font-size:13.5px;color:var(--mute)">Each card uses the packaged image. Upload an image here to replace it (it stays a draft until you publish it). Removing your upload returns the card to the default image. Cement currently shows the approved Construction image until you upload its own.</p><div class="tablewrap"><table><thead><tr><th>Name</th><th>Now</th><th>Source</th><th>Actions</th></tr></thead><tbody>${MASTER.industry.map(x=>row('industry',x)).join('')}${MASTER.type.map(x=>row('type',x)).join('')}</tbody></table></div></div>`}
function adminMasters(){""")
rep("${one('type','Project types (candidate list)','Order here is the order on the public Explore by Project Type page.')}`);","${one('type','Project types (candidate list)','Order here is the order on the public Explore by Project Type page.')}${artPanel()}`);")

# ---- V4.9.9 V496-01: MIME from the validated file content, never from the display title ----
rep("if(!f.size)return{ok:false,t:`${f.name}: file is empty.`};return{ok:true,kind}}","if(!f.size)return{ok:false,t:`${f.name}: file is empty.`};return{ok:true,kind,mime:{pdf:'application/pdf',png:'image/png',jpg:'image/jpeg',webp:'image/webp'}[real]}}")
# ---- V4.9.9 UAT-14: external HTTPS deliverables (a link is a documents row without a file) ----
rep("d.live={url:MB.pubUrl(d),name:d.name,","d.live={ext:d.ext||null,url:MB.pubUrl(d),name:d.name,")
rep("function docPreview(id){const d=DOCS[id];if(!d)return;","function docPreview(id){const d=DOCS[id];if(!d)return;if(d.kind==='link'){if(urlOk(d.ext))window.open(d.ext,'_blank','noopener,noreferrer');return}")
rep("Published files can be downloaded by anyone who knows the address, even though the viewer hides its own buttons.","${d.kind==='link'?'Every visitor will see this link. MPU cannot restrict who opens an external site: publish only an address the owner has approved for public use.':'Published files can be downloaded by anyone who knows the address, even though the viewer hides its own buttons.'}")
rep("<td>${d.kind==='image'?'Image':'PDF'}</td>","<td>${dtype(d)}</td>")
rep("${kb(d.size)} · v${d.version} · ${esc(d.updated)}</small></td>","${d.kind==='link'?esc(d.ext||''):kb(d.size)} · v${d.version} · ${esc(d.updated)}</small></td>")
rep("""<label class="chip">Replace<input type="file" hidden data-up="replace:${d.id}" accept=".pdf,.png,.jpg,.jpeg,.webp"></label>${d.status==='published'""","""${d.kind==='link'?'':`<label class="chip">Replace<input type="file" hidden data-up="replace:${d.id}" accept=".pdf,.png,.jpg,.jpeg,.webp"></label>`}${d.status==='published'""")
rep("'open-review'(b){","""'ln-add'(b){const E=ADMIN.edit;if(!E)return;const i=+b.dataset.p,P=phE(),ph=P[i];if(!ph)return;const g=k=>(document.getElementById(k+i)||{value:''}).value.trim();
  const t=g('lnt'),u=g('lnu'),ds=g('lnd'),er=[];if(!t)er.push('A title is required.');if(t.length>150)er.push('The title is too long (maximum 150 characters).');if(!urlOk(u))er.push('Enter a valid HTTPS address (https://…). javascript:, data:, file: and plain http: are not accepted.');if(u.length>500)er.push('The address is too long (maximum 500 characters).');if(ds.length>600)er.push('The description is too long (maximum 600 characters).');
  if((ph.docs||[]).length>=50)er.push('A phase can hold at most 50 deliverables.');
  if(er.length){openDlg('The link was not added',er.map(x=>`<div class="errmsg">✕ ${esc(x)}</div>`).join(''),[{label:'Close'}]);return}
  const id=nextDocId();const d=DOCS[id]={id,name:t,kind:'link',ext:new URL(u).href,desc:ds,hasDesc:true,size:0,url:null,status:'draft',vis:'private',version:1,updated:nowS()};
  ph.docs=ph.docs||[];ph.docs.push(id);phAttach(id);phDirty();alog('Added external link '+t);MB.linkSave(d);render()},
 'open-review'(b){""")
rep("if(ds.mv&&ADMIN.edit){","""if(ds.du&&DOCS[ds.du]){const d=DOCS[ds.du],v=t0.value.trim();if(!urlOk(v)){openDlg('The address was not changed','<div class="errmsg">✕ Enter a valid HTTPS address (https://…). javascript:, data:, file: and plain http: are not accepted.</div>',[{label:'Close'}]);t0.value=d.ext||'';return}d.ext=new URL(v).href;t0.value=d.ext;alog('Edited link address '+d.name);MB.docMeta(d);return}
 if(ds.mv&&ADMIN.edit){""")
rep("""const list=ds.length?ds.map(d=>`<a class="chip" href="#/doc/${d.id}">View document: ${esc(d.name)}""","""const list=ds.length?ds.map(d=>d.kind==='link'?(urlOk(d.ext)?`<a class="chip" href="${esc(d.ext)}" target="_blank" rel="noopener noreferrer">🌐 View Online: ${esc(d.name)}${MODE==='review'&&d.status!=='published'?' (draft)':''}</a>`:''):`<a class="chip" href="#/doc/${d.id}">View document: ${esc(d.name)}""")
# ---- V4.9.9 UAT-17: deliverable buttons never break a word; consistent size for View Document / View Online (mobile only) ----
rep(".phl{list-style:none;margin:6px 0 0;padding:0}",".phl{list-style:none;margin:6px 0 0;padding:0}.phd .lbl .w{white-space:nowrap}.phd .chip{text-align:left}.phd .chip>.lbl{margin-left:4px}.phd>div{min-width:0;overflow-wrap:anywhere}.phd>a.chip{flex:0 0 auto;white-space:nowrap}\n@media (pointer:coarse),(max-width:820px){.phd{flex-wrap:wrap}.phd>div{flex:1 1 150px}.phd>a.chip{box-sizing:border-box;width:136px;min-height:52px;justify-content:center;gap:8px;line-height:1.15;word-break:keep-all;overflow-wrap:normal;hyphens:none;white-space:normal}.phd>a.chip .lbl{display:flex;flex-direction:column;align-items:flex-start}.phd>a.chip .lbl .w{display:block}}")
# ---- V4.9.9 UAT-16: breadcrumb items and separators share one baseline on touch/mobile (links are 44 px tall there; separators and the current page were not) ----
rep(".crumbs .sep{opacity:.5}",".crumbs .sep{opacity:.5}\n@media (pointer:coarse),(max-width:820px){.crumbs{align-items:center}.crumbs>.sep,.crumbs>span[aria-current]{display:inline-flex;align-items:center;min-height:44px;line-height:1.2}.crumbs>a{line-height:1.2}}")
# ---- UAT-08 Series episodes (structured, independently published child entries of a Series) ----
rep("</div></div><div class=\"row\">${back(backHref,backLabel)}</div>`);\n}","</div></div>${coll==='series'?episodesPanel(r):''}<div class=\"row\">${back(backHref,backLabel)}</div>`);\n}")
rep("${LAB(c)?phasesEditor(d,c):''}\n ${histPanel(c,rec)}","${LAB(c)?phasesEditor(d,c):''}${c==='series'?episodesEditor(d,rec):''}\n ${histPanel(c,rec)}")
# legacy simple-link episode editor stays available (previously accepted UAT-08 functionality is retained)
rep(" epValidate(c,d,er);phValidate(c,d,er);"," epValidate(c,d,er);phValidate(c,d,er);epxValidate(c,d,er);")
rep("if(spec.startsWith('replace:')){const d=DOCS[spec.slice(8)];if(!d)continue;","if(spec.startsWith('ep-art:')&&c.kind!=='image'){ADMIN.msgs.push({ok:false,t:f.name+': episode artwork must be a PNG, JPG or WebP image.'});continue}\n  if(spec.startsWith('replace:')){const d=DOCS[spec.slice(8)];if(!d)continue;")
rep("if((spec==='new'||spec.startsWith('phase:'))&&ADMIN.edit","epUploaded(spec,id,c);if((spec==='new'||spec.startsWith('phase:'))&&ADMIN.edit")
rep("const ds=(r.docs||[]).map(DV).filter(docVis);","const ds=(r.docs||[]).filter(i=>!epRefs(r).includes(i)).map(DV).filter(docVis);")
rep("if((r.docs||[]).includes(id)||r.image===id)out.push([c,r])","if((r.docs||[]).includes(id)||r.image===id||epRefs(r).includes(id))out.push([c,r])")
rep("if(Array.isArray(r.phases))r.phases.forEach(p=>p.docs=(p.docs||[]).filter(x=>x!==id));if(r.image===id)r.image=null}));if(ADMIN.edit){","if(Array.isArray(r.phases))r.phases.forEach(p=>p.docs=(p.docs||[]).filter(x=>x!==id));epStrip(r,id);if(r.image===id)r.image=null}));if(ADMIN.edit){")
rep("if(Array.isArray(ADMIN.edit.data.phases))ADMIN.edit.data.phases.forEach(p=>p.docs=(p.docs||[]).filter(x=>x!==id));","if(Array.isArray(ADMIN.edit.data.phases))ADMIN.edit.data.phases.forEach(p=>p.docs=(p.docs||[]).filter(x=>x!==id));epStrip(ADMIN.edit.data,id);")
rep("const ACT={\n ...MBACT,\n mode(){","const ACT={\n ...MBACT,\n ...epActs(),\n mode(){")
rep("details.ph{border:1px solid",".epcards{display:flex;flex-direction:column;gap:16px}.epc{display:grid;grid-template-columns:minmax(0,340px) minmax(0,1fr);gap:16px;align-items:start;border:1px solid rgba(120,160,210,.35);border-radius:12px;padding:12px;background:rgba(6,18,36,.35)}.epc .epimg{display:block;padding:0;margin:0;border:1px solid rgba(212,175,55,.45);border-radius:10px;background:rgba(0,0,0,.25);cursor:zoom-in;overflow:hidden}.epc .epimg img{display:block;width:100%;height:auto;object-fit:contain}.epc h4{margin:2px 0 6px;font-size:18px;overflow-wrap:anywhere}.epc p{margin:0 0 10px}.epc .eyebrow{margin:0}.epc:not(:has(.epimg)){grid-template-columns:minmax(0,1fr)}@media (max-width:640px){.epc{grid-template-columns:minmax(0,1fr)}}.epx{border:1px solid var(--line,#2a3a4d);border-radius:10px;padding:10px;margin-bottom:12px}.epx .fld input[type=text],.epx .fld input[type=url],.epx .fld textarea{width:100%}\ndetails.ph{border:1px solid")
open(dst,'w',encoding='utf-8').write(s)
print('patched ->',dst)
