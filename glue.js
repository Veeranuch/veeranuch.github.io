/* ============ BACKEND (Supabase staging): sign-in with TOTP, persistence, audit view ============
   Active only when mpu-config.js is present. Without it every function below is inert and the demo behaves exactly as V4.8.1. */
const MB=(()=>{
 const P=window.MPUB||{on:false};
 const KIND={projects:'project',solutions:'solution',challenges:'challenge',games:'game',courses:'course',books:'book',series:'series',career:'career',education:'education'};
 const COLL={};Object.keys(KIND).forEach(c=>COLL[KIND[c]]=c);
 const META=['id','slug','status','live','history','pending','ver','updated'];
 const M={on:!!P.on,known:new Set(),sv:{},q:Promise.resolve(),busy:0,msg:'',bad:false,audit:[],wl:{},me:null,email:'',
  auth:{step:'login',err:'',busy:false,email:'',enroll:null,factor:null}};
 const fmt=t=>t?String(t).slice(0,16).replace('T',' '):'';
 const hhmm=()=>new Date().toTimeString().slice(0,8);
 const nsort=(a,b)=>(parseInt(String(a.id).replace(/\D/g,''))||0)-(parseInt(String(b.id).replace(/\D/g,''))||0)||String(a.id).localeCompare(String(b.id));
 const dataOf=r=>{const d=snapR(r);META.forEach(k=>delete d[k]);return d};
 const norm=v=>JSON.stringify(v==null?'':v,(k,x)=>x&&typeof x==='object'&&!Array.isArray(x)?Object.keys(x).sort().reduce((o,y)=>(o[y]=x[y],o),{}):x);
 function reset(){Object.keys(DOCS).forEach(k=>{if(DOCS[k].url&&DOCS[k].url.startsWith('blob:'))URL.revokeObjectURL(DOCS[k].url);delete DOCS[k]});Object.keys(STORE).forEach(k=>STORE[k]=[]);Object.keys(PROFILE).forEach(k=>delete PROFILE[k]);Object.assign(PROFILE,blank({id:'PROFILE',title:'',certification:'',summary:'',tools:''}))}
 function place(row,r){if(row.kind==='profile'){Object.keys(PROFILE).forEach(k=>delete PROFILE[k]);Object.assign(PROFILE,r)}else{const c=COLL[row.kind];if(c)STORE[c].push(r)}}
 function mkRec(row){const d=row.data||{};const r=blank(Object.assign({},d,{id:row.id,slug:row.slug,status:row.status==='archived'?'draft':row.status,updated:fmt(row.updated_at)}));
  r.docs=(d.docs||[]).filter(i=>DOCS[i]);if(r.image&&!DOCS[r.image])r.image=null;r.note=d.note||'';return r}
 function setMasters(rows){const pick=n=>rows.filter(x=>x.list_name===n).sort((a,b)=>a.sort-b.sort).map(x=>({t:x.label,s:x.value,active:x.active!==false}));
  const i=pick('industry'),t=pick('project_type');if(i.length)MASTER.industry=i;if(t.length)MASTER.type=t;M.noPush=true;try{syncMasters()}finally{M.noPush=false}}
 M.stat=(t,bad)=>{M.msg=t;M.bad=!!bad;const e=document.getElementById('bkstat');if(e){e.textContent=t;e.className=bad?'errmsg':''}};
 M.fail=(label,e)=>{const exp=e&&(e.status===401||e.status===403);M.stat('NOT SAVED: '+label+' failed ('+(e&&e.message||e)+')',true);
  openDlg('Could not complete: '+esc(label),`<div class="errmsg">${esc(e&&e.message||String(e))}</div><p>${exp?'Your session may have expired or lacks permission. Sign out and sign in again with your authenticator code.':'Nothing was changed on the server for this step. Your edits are still in this tab; try again.'}</p>`,[{label:'Close'}])};
 M.job=(label,fn)=>{M.busy++;M.stat('Saving to Supabase staging…');const p=M.q.then(fn);M.q=p.catch(()=>{});
  return p.then(v=>{M.busy--;M.auditStale=true;M.stat('Saved to Supabase staging · '+hhmm());if(location.hash==='#/admin/audit'&&!M.busy)render();return v},e=>{M.busy--;M.fail(label,e);throw e})};
 M.run=(label,srv,loc)=>{if(!M.on){loc();return}srv().then(()=>loc()).catch(()=>{})};
 async function writeRec(c,r){const kind=c==='profile'?'profile':KIND[c];
  if(!M.known.has(r.id)){await P.rest('POST','records',{id:r.id,kind,slug:r.slug||r.id.toLowerCase(),status:'draft',data:dataOf(r)},'return=minimal');M.known.add(r.id)}
  else await P.rest('PATCH','records?id=eq.'+encodeURIComponent(r.id),{data:dataOf(r),slug:r.slug||r.id.toLowerCase()},'return=minimal')}
 M.afterSave=(c,r)=>{if(!M.on)return;M.job('Saving “'+r.title+'”',()=>writeRec(c,r)).catch(()=>{})};
 M.publish=(c,r,note)=>M.job('Publishing “'+r.title+'”',async()=>{await writeRec(c,r);const v=await P.rpc('publish_record',{p_id:r.id,p_note:note||null});M.sv[r.id]=v;return v});
 M.unpublish=r=>M.job('Unpublishing “'+r.title+'”',()=>P.rpc('unpublish_record',{p_id:r.id}));
 M.remove=(c,r)=>M.job('Deleting “'+r.title+'”',async()=>{if(!M.known.has(r.id))return;if(r.status==='published')await P.rpc('unpublish_record',{p_id:r.id});
  await P.rest('DELETE','records?id=eq.'+encodeURIComponent(r.id),undefined,'return=minimal');M.known.delete(r.id)});
 M.rollback=(c,r,H)=>M.job('Rolling back “'+r.title+'”',async()=>{const d=clone(H.snap);META.forEach(k=>delete d[k]);
  await P.rest('PATCH','records?id=eq.'+encodeURIComponent(r.id),{data:d},'return=minimal');const v=await P.rpc('publish_record',{p_id:r.id,p_note:'Rolled back to v'+H.v});M.sv[r.id]=v;return v});
 M.pushMasters=()=>{if(!M.on||M.noPush||!ADMIN.in)return;M.job('Saving lists',async()=>{
  for(const [l,db] of [['industry','industry'],['type','project_type']]){
   const rows=MASTER[l].map((x,i)=>({list_name:db,value:x.s,label:x.t,sort:i+1,active:x.active}));
   if(rows.length)await P.rest('POST','master_lists?on_conflict=list_name,value',rows,'resolution=merge-duplicates,return=minimal');
   await P.rest('DELETE','master_lists?list_name=eq.'+db+(rows.length?'&value=not.in.('+encodeURIComponent(rows.map(x=>'"'+x.value+'"').join(','))+')':''),undefined,'return=minimal')}}).catch(()=>{})};
 M.auditAt=0;M.loadAudit=async()=>{M.audit=await P.rest('GET','audit_log?select=*&order=id.desc&limit=200');M.auditAt=Date.now()};
 M.loadPublic=async()=>{const [pr,ml,pd]=await Promise.all([P.pub('published_records?select=*&order=record_id'),P.pub('master_lists?select=*&order=sort'),P.pub('published_documents?select=*').catch(()=>[])]);
  reset();pd.forEach(x=>{const k=x.external_url?'link':kindOf(x.mime);DOCS[x.id]={id:x.id,ext:x.external_url||null,name:x.title,kind:k,size:x.size_bytes,url:null,status:'published',vis:'public',version:x.version,updated:'',sanitized:!!x.sanitized,desc:x.description||'',live:{url:x.external_url?null:P.pubUrl(x.storage_path),ext:x.external_url||null,name:x.title,desc:x.description||'',size:x.size_bytes,kind:k,version:x.version,sanitized:!!x.sanitized}}});
  pr.forEach(row=>{const r=mkRec(Object.assign({},row,{id:row.record_id,status:'published',updated_at:row.published_at}));r.ver=row.version;r.live=clone(row.data||{});place(row,r)});
  Object.keys(STORE).forEach(c=>STORE[c].sort(nsort));setMasters(ml);M.ready=true};
 M.loadAdmin=async()=>{
  const adm=await P.rest('GET','admin_users?select=user_id');if(!adm||!adm.length){const e=new Error('This account is not authorised for the Admin Portal.');e.status=403;throw e}
  const [rows,pub,vers,ml,wl,dr]=await Promise.all([P.rest('GET','records?select=*&order=id'),P.rest('GET','published_records?select=*'),
   P.rest('GET','record_versions?select=record_id,version,note,created_at,data&state=eq.published&order=version.desc'),P.rest('GET','master_lists?select=*&order=sort'),P.rest('GET','public_field_whitelist?select=*'),P.rest('GET','documents?select=*&order=created_at')]);
  M.wl={};wl.forEach(x=>(M.wl[x.kind]=M.wl[x.kind]||[]).push(x.field));
  const live={};pub.forEach(x=>live[x.record_id]=x);const hist={};vers.forEach(v=>(hist[v.record_id]=hist[v.record_id]||[]).push(v));
  reset();M.known=new Set();dr.forEach(x=>DOCS[x.id]=M.docRow(x));
  rows.forEach(row=>{M.known.add(row.id);const r=mkRec(row);const H=hist[row.id]||[];
   r.history=H.map(v=>({v:v.version,at:fmt(v.created_at),action:'Published'+(v.note?' · '+v.note:''),snap:Object.assign(blank({}),v.data||{},{id:row.id})}));
   r.ver=H.length?H[0].version:0;const L=live[row.id];
   if(L&&row.status==='published'){r.live=clone(L.data||{});r.pending=(M.wl[row.kind]||[]).some(f=>norm(M.pubOf(f,r[f]))!==norm(r.live[f]))}
   place(row,r)});
  Object.keys(STORE).forEach(c=>STORE[c].sort(nsort));setMasters(ml);await M.loadAudit().catch(()=>{});
  const st=await P.state();M.email=st.email;M.me=P.userId();M.ready=true;M.fetchFiles().catch(()=>{})};
 M.boot=async()=>{MODE='public';
  if(P.restore()){if(P.aal()==='aal2'){try{await M.loadAdmin();ADMIN.in=true;return}catch(e){M.wipe()}}await P.signOut()}
  await M.loadPublic()};
 /* WP2-02: every private client-side trace is cleared unconditionally, before anything that could fail (network, reload). */
 M.wipe=()=>{reset();ADMIN.in=false;ADMIN.edit=null;ADMIN.log=[];ADMIN.msgs=[];ADMIN.flash='';M.audit=[];M.auditAt=0;M.auditStale=false;M.known=new Set();M.sv={};M.wl={};M.me=null;M.email='';M.msg='';M.bad=false;M.bk={busy:false,msg:'',ok:true};MODE='public'};
 M.out=async()=>{M.wipe();M.auth={step:'login',err:'',busy:false,email:'',enroll:null,factor:null};render();try{await P.signOut()}catch(e){}
  try{await M.loadPublic()}catch(e){M.wipe()}location.hash='#/admin';render()};
 /* WP2-04: no demo fallback. Without a valid backend configuration nothing from the prototype is shown. */
 M.failClosed=()=>{if(document.getElementById('fc'))return;document.body.innerHTML='<main id="fc" role="alert" style="max-width:560px;margin:12vh auto;padding:0 16px;font-family:system-ui,sans-serif;color:#eee;background:#111"><h1 style="font-size:22px">Service not available</h1><p>This site is not connected to its data service (configuration missing or invalid). No content is shown.</p></main>';document.body.style.background='#111'};
 /* ---- sign-in screens ---- */
 const friendly=e=>{const m=String(e&&e.message||e);if(/invalid login|invalid credentials/i.test(m))return'The email or password is not correct.';if(/invalid.*(totp|code)|code.*invalid|mfa/i.test(m))return'The code was not accepted. Use the current 6-digit code from your authenticator app.';if(/rate|too many|429/i.test(m)||(e&&e.status===429))return'Too many attempts. Wait a minute and try again.';if(/Failed to fetch|NetworkError|Load failed/i.test(m))return'Cannot reach the server. Check your connection and try again.';return m};
 const qrSrc=q=>q?'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(String(q).replace(/^data:image\/svg\+xml;(charset=)?utf-8,/,'')):'';
 M.login=()=>{const a=M.auth,err=a.err?`<div class="errbox" role="alert"><div class="errmsg">${esc(a.err)}</div></div>`:'';
  const head='<div class="adlogin"><div class="panel" style="max-width:520px;margin:auto"><div class="eyebrow">Owner area</div><h1 class="gold" style="font-size:26px;margin-bottom:6px">MPU Admin Portal</h1>';
  const back='<div class="row"><a class="btn" href="#/gallery">‹ Back to public site</a></div></div></div>';
  const codeForm=(btn)=>`<div class="fld"><label for="lg_code">6-digit code from your authenticator app</label><input id="lg_code" type="text" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9 ]*" maxlength="8" required></div><button class="btn" type="submit" style="width:100%;justify-content:center"${a.busy?' disabled':''}>${btn}</button>`;
  let b;
  if(a.step==='enroll')b=`<p class="note"><b>Set up your authenticator app (one time).</b> Scan the code with an authenticator app (for example Google Authenticator, Microsoft Authenticator or 1Password), then enter the 6-digit code it shows.</p>${err}<div style="text-align:center;margin:10px 0">${a.enroll&&a.enroll.qr?`<img src="${qrSrc(a.enroll.qr)}" alt="QR code to add MPU Admin to your authenticator app" width="200" height="200" style="background:#fff;padding:8px;border-radius:8px">`:''}</div><p style="font-size:13px;color:var(--mute)">Cannot scan? Enter this key manually: <code>${esc(a.enroll&&a.enroll.secret||'')}</code></p><form data-bkform="code">${codeForm(a.busy?'Checking…':'Confirm and sign in')}</form>`;
  else if(a.step==='verify')b=`<p class="note">Enter the current code from your authenticator app to finish signing in.</p>${err}<form data-bkform="code">${codeForm(a.busy?'Checking…':'Verify and sign in')}</form>`;
  else b=`<p class="note">Owner sign-in. Public sign-up is disabled. After the password you will be asked for an authenticator code.</p>${err}<form data-bkform="login"><div class="fld"><label for="lg_email">Email</label><input id="lg_email" type="email" autocomplete="username" required value="${esc(a.email)}"></div><div class="fld"><label for="lg_pw">Password</label><input id="lg_pw" type="password" autocomplete="current-password" required></div><button class="btn" type="submit" style="width:100%;justify-content:center"${a.busy?' disabled':''}>${a.busy?'Signing in…':'Sign in'}</button></form>`;
  return head+b+back};
 async function afterPw(st){const a=M.auth;
  if(st.aal==='aal2'){await enter();return}
  if(st.verified.length){a.step='verify';a.factor=st.verified[0].id}else{a.enroll=await P.enroll();a.factor=a.enroll.id;a.step='enroll'}}
 async function enter(){await M.loadAdmin();M.auth={step:'login',err:'',busy:false,email:'',enroll:null,factor:null};ADMIN.in=true;alog('Signed in');location.hash='#/admin/dashboard'}
 M.submit=async form=>{const a=M.auth;if(a.busy)return;a.err='';a.busy=true;
  const kind=form.dataset.bkform;let em,pw,code;
  if(kind==='login'){em=(document.getElementById('lg_email').value||'').trim();pw=document.getElementById('lg_pw').value;a.email=em}else code=document.getElementById('lg_code').value;
  render();
  try{if(kind==='login')await afterPw(await P.signIn(em,pw));else{await P.verify(a.factor,code);await enter()}}
  catch(e){if(!ADMIN.in)M.wipe();a.err=friendly(e);if(e&&e.status===403&&/not authorised/i.test(e.message)){try{await P.signOut()}catch(x){}a.step='login'}}
  a.busy=false;render()};
 /* ---- banner, audit, notices ---- */
 M.banner=()=>`<div class="admwarn" role="note">STAGING · signed in as <b>${esc(M.email||'owner')}</b> · records, version history and the audit log are stored in the Supabase staging project (Free plan). Documents and images are stored in Supabase Storage (private bucket; a public copy exists only while a file is published). Backup and restore are manual (Backup &amp; restore page). <span id="bkstat"${M.bad?' class="errmsg"':''}>${esc(M.msg)}</span></div>`;
 M.auditPage=()=>{if(M.auditStale||Date.now()-M.auditAt>30000){M.auditStale=false;M.auditAt=Date.now();M.loadAudit().then(()=>{if(location.hash==='#/admin/audit')render()}).catch(e=>M.fail('Loading the audit log',e))}
  const who=id=>!id?'system':id===M.me?'Owner (you)':String(id).slice(0,8);
  const rows=M.audit.map(a=>{const d=a.detail||{};return `<tr><td>${esc(fmt(a.at))}</td><td>${esc(who(a.actor))}</td><td>${esc(a.action)}</td><td>${esc(a.entity)} ${esc(a.entity_id||'')}</td><td>${esc(d.title||'')}${d.version?' · v'+esc(d.version):''}${d.note?' · '+esc(d.note):''}${d.status?` <small>(${esc(d.status)})</small>`:''}</td></tr>`}).join('');
  return admShell('audit','Audit log',`<div class="panel"><p class="note">Stored in the staging database. Append-only: entries cannot be edited or deleted from this portal or by the API (database rules refuse it). Showing the latest ${M.audit.length}. Times are UTC.</p><div class="row" style="margin:0 0 8px"><button class="chip" data-act="bk-audit">Refresh</button></div><div class="tablewrap"><table><thead><tr><th>When (UTC)</th><th>Who</th><th>Action</th><th>Record</th><th>Detail</th></tr></thead><tbody>${rows||'<tr><td colspan="5">No entries.</td></tr>'}</tbody></table></div></div>`)};
 M.notYet=n=>`<div class="panel"><h2>Not connected yet</h2><p>Bulk import is deferred (approved scope decision SD08). The approved master data was already loaded into the database as drafts by migration 003. The page is disabled rather than left to appear as if it worked.</p></div>`;
 M.arch=()=>admShell('architecture','Security & architecture',`<div class="panel"><h2>Staging build: what is real and what is not</h2><div class="tablewrap"><table><thead><tr><th>Capability</th><th>Status in this staging build</th></tr></thead><tbody>
 <tr><td>Administrator sign-in</td><td>Supabase Auth: email and password, then authenticator-app code (TOTP). Public sign-up is disabled. The database refuses working data unless the session is MFA-verified (aal2) and the user is on the admin list.</td></tr>
 <tr><td>Record storage</td><td>Supabase Postgres (Free plan) with row-level security. Visitors can read only the published snapshot.</td></tr>
 <tr><td>Publish / unpublish / versions</td><td>Server-side functions write a numbered version, the public snapshot (public fields only; Source and internal notes are never copied) and an audit entry.</td></tr>
 <tr><td>Audit trail</td><td>Append-only table, shown on the Audit log page.</td></tr>
 <tr><td>Documents and images</td><td>Supabase Storage. Master files stay in a private bucket that only a verified administrator can read; Publish copies a file to a public bucket, Unpublish removes the copy. Only Public-class files with rights confirmed can be published.</td></tr>
 <tr><td>Backup and restore</td><td>Manual: one ZIP with the data and the actual files; restore is an administrator-only server function that is written to the audit log. No automatic backups on the Free plan.</td></tr>
 <tr><td>Static public deploy</td><td>Not performed. Visitors read the snapshot live from the database in this staging build; no deployment or merge to main has happened.</td></tr></tbody></table></div></div>`);
 /* ---- documents and images: standard Supabase Storage ----
    Master copy of every file: private bucket docs-private at <id>/v<version>-<name>. A public copy exists in docs-public only while the file is published. */
 const kindOf=m=>m==='application/pdf'?'pdf':m==='text/uri-list'?'link':'image';
 const safe=n=>String(n).replace(/[^A-Za-z0-9._-]+/g,'_').replace(/^\.+/,'').slice(-80)||'file';
 const MIME={pdf:'application/pdf',png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',webp:'image/webp'};
 const mimeFor=n=>MIME[(String(n).split('.').pop()||'').toLowerCase()]||'application/octet-stream';
 const hex=buf=>[...new Uint8Array(buf)].map(x=>x.toString(16).padStart(2,'0')).join('');
 const sha=async b=>hex(await crypto.subtle.digest('SHA-256',b instanceof Blob?await b.arrayBuffer():b));
 const enc=encodeURIComponent;
 M.norm=norm;
 M.pubUrl=d=>M.on&&d.pp?P.pubUrl(d.pp):d.url;
 /* WP2-06: a public copy must be really gone before the portal reports a file as unpublished/removed. Errors are NOT swallowed. */
 M.purgePublic=async path=>{if(!path)return;await P.del('docs-public',[path]);let st=0;try{st=(await fetch(P.pubUrl(path),{cache:'no-store'})).status}catch(e){st=0}
  if(st===200)throw new Error('The public copy of the file is still reachable after deletion. The file stays Published; try Unpublish again.')};
 M.docRow=row=>{const lk=!!row.external_url,k=lk?'link':kindOf(row.mime),pend=!lk&&row.published&&row.public_version!==row.current_version;
  const d={id:row.id,name:row.title,kind:k,mime:row.mime,size:row.size_bytes,url:null,status:row.published?'published':(row.public_version!=null?'unpublished':'draft'),vis:row.classification,version:row.current_version,updated:fmt(row.created_at),sanitized:!!row.sanitized,desc:row.description||'',hasDesc:('description' in row),sp:lk?null:row.storage_path,pp:row.public_path||null,pending:!!pend,ext:row.external_url||null};
  if(row.published&&(row.public_path||lk))d.live={ext:row.external_url||null,url:lk?null:P.pubUrl(row.public_path),name:row.title,desc:row.description||'',size:row.size_bytes,kind:k,version:row.public_version,sanitized:!!row.sanitized};
  return d};
 M.ensure=async d=>{if(d.url)return d.url;if(!d.sp)throw new Error('The file has no stored copy.');const b=await P.dl('docs-private',d.sp);d.url=URL.createObjectURL(b);d.missing=false;return d.url};
 M.fetchFiles=async()=>{const q=Object.values(DOCS).filter(d=>!d.url&&d.sp);let i=0;
  const w=async()=>{while(i<q.length){const d=q[i++];try{await M.ensure(d)}catch(e){d.missing=true}}};
  await Promise.all([w(),w()]);if(q.length&&!ADMIN.edit)render()};
 M.resync=async()=>{try{await M.loadAdmin();ADMIN.in=true;render()}catch(e){}};
 M.docUp=(d,f,isNew,realMime)=>{if(!M.on)return;const ver=d.version,name=d.name,id=d.id,mime=realMime;d.mime=mime;
  M.job('Uploading “'+name+'”',async()=>{if(!['application/pdf','image/png','image/jpeg','image/webp'].includes(mime))throw new Error('Unsupported or unverified file type. Only PDF, PNG, JPG and WebP files whose content matches are accepted.');
   const path=id+'/v'+ver+'-'+safe(f.name||d.fname||'file'),hash=await sha(f),old=d.sp;
   await P.put('docs-private',path,f,mime);
   if(isNew)await P.rest('POST','documents',{id,title:name,classification:'private',rights_cleared:false,mime,size_bytes:f.size,sha256:hash,storage_path:path,current_version:ver,published:false},'return=minimal');
   else await P.rest('PATCH','documents?id=eq.'+id,{mime,size_bytes:f.size,sha256:hash,storage_path:path,current_version:ver},'return=minimal');
   d.sp=path;if(old&&old!==path)try{await P.del('docs-private',[old])}catch(e){}}).catch(()=>M.resync())};
 /* V496-02: the database (private.public_data) strips every reference to a document that is not published+Public. This mirrors it so a draft that only differs by hidden references is not shown as "newer draft pending". */
 M.docOk=id=>{const d=DOCS[id];return !!d&&d.status==='published'&&d.vis==='public'};
 M.pubOf=(f,v)=>{if(f==='docs')return Array.isArray(v)?v.filter(M.docOk):v;if(f==='image')return M.docOk(v)?v:null;
  if(f==='phases')return Array.isArray(v)?v.map(p=>{const o={id:p.id,name:p.name,docs:(p.docs||[]).filter(M.docOk)};if(p.desc)o.desc=p.desc;return o}).filter(p=>p.docs.length):v;
  if(f==='episode_list')return Array.isArray(v)?v.filter(e=>e&&e.status==='published'&&e.id&&String(e.title||'').trim()).map(e=>{const o={id:e.id,no:e.no,special:!!e.special,title:e.title};if(e.desc)o.desc=e.desc;if(/^https:\/\/(www\.)?(linkedin\.com|lnkd\.in)(\/[^\s]*)?$/i.test(e.url||''))o.url=e.url;if(M.docOk(e.art))o.art=e.art;o.docs=(e.docs||[]).filter(M.docOk);return o}):v;
  if(f==='episodes'&&typeof v==='string')return v.split(/\r?\n/).map(l=>l.split('|').map(x=>x.trim()).filter((x,i)=>i===0||!/^doc:/i.test(x)||M.docOk(x.slice(4).trim())).join(' | ')).join('\n');return v};
 M.docMeta=d=>M.job('Saving file details',async()=>{const body={title:d.name};if(d.desc||d.hasDesc)body.description=d.desc||null;if(d.kind==='link')body.external_url=d.ext;await P.rest('PATCH','documents?id=eq.'+d.id,body,'return=minimal');if(d.live){d.live.name=d.name;d.live.desc=d.desc||'';if(d.kind==='link')d.live.ext=d.ext}}).catch(()=>M.resync());
 /* UAT-14: an external HTTPS link is a documents row without a file (mime text/uri-list, external_url); it uses the same class, rights, publish, audit and backup rules */
 M.linkSave=d=>{if(!M.on)return;M.job('Saving link “'+d.name+'”',()=>P.rest('POST','documents',{id:d.id,title:d.name,description:d.desc||null,classification:'private',rights_cleared:false,mime:'text/uri-list',size_bytes:1,storage_path:'link:'+d.id,external_url:d.ext,current_version:1,published:false},'return=minimal')).catch(()=>M.resync())};
 M.docPublishRaw=async d=>{if(d.kind==='link'){await P.rest('PATCH','documents?id=eq.'+d.id,{published:true,rights_cleared:true,public_version:d.version},'return=minimal');return}const path=d.sp,old=d.pp;
  try{await P.del('docs-public',[path])}catch(e){}
  await P.copy(path,path);
  try{await P.rest('PATCH','documents?id=eq.'+d.id,{published:true,rights_cleared:true,public_path:path,public_version:d.version,sanitized:!!d.sanitized},'return=minimal')}
  catch(e){try{await P.del('docs-public',[path])}catch(x){}throw e}
  d.pp=path;if(old&&old!==path)await M.purgePublic(old)};
 M.docPublish=d=>M.job('Publishing file “'+d.name+'”',()=>M.docPublishRaw(d));
 M.docUnpublishRaw=async d=>{if(d.kind==='link'){await P.rest('PATCH','documents?id=eq.'+d.id,{published:false},'return=minimal');return}const old=d.pp;
  await M.purgePublic(old);
  await P.rest('PATCH','documents?id=eq.'+d.id,{published:false,public_path:null},'return=minimal');d.pp=null};
 M.docUnpublish=d=>M.job('Unpublishing file “'+d.name+'”',()=>M.docUnpublishRaw(d));
 /* UAT08-03: independent publication of ONE episode. Documents first (so the snapshot can resolve them), then the database function; on a database failure the files this call published are withdrawn again. */
 M.epStatus=(r,epId,status,docs)=>M.job((status==='published'?'Publishing':'Unpublishing')+' episode',async()=>{
  if(status==='published'){const did=[];try{for(const d of docs){if(d.vis!=='public')continue;await M.docPublishRaw(d);did.push(d)}
    return await P.rpc('set_episode_status',{p_series:r.id,p_episode:epId,p_status:'published'})}
   catch(e){for(const d of did)try{await M.docUnpublishRaw(d)}catch(x){}throw e}}
  const v=await P.rpc('set_episode_status',{p_series:r.id,p_episode:epId,p_status:'draft'});
  for(const d of docs)await M.docUnpublishRaw(d);return v});
 M.docClass=(d,unpub)=>{if(!M.on)return;const old=d.pp;
  M.job('Classifying “'+d.name+'”',async()=>{if(unpub&&d.kind!=='link')await M.purgePublic(old);
   await P.rest('PATCH','documents?id=eq.'+d.id,Object.assign({classification:d.vis},unpub?(d.kind==='link'?{published:false}:{published:false,public_path:null}):{}),'return=minimal');if(unpub)d.pp=null}).catch(()=>M.resync())};
 M.docSan=d=>{if(!M.on)return;if(d.live){d.live.sanitized=d.sanitized;d.pending=d.version!==d.live.version}
  M.job('Saving file label',()=>P.rest('PATCH','documents?id=eq.'+d.id,{sanitized:!!d.sanitized},'return=minimal')).catch(()=>M.resync())};
 M.docRemove=(d,L)=>M.job('Removing file “'+d.name+'”',async()=>{
  for(const [c,r] of L){if(!M.known.has(r.id))continue;const data=dataOf(r);data.docs=(data.docs||[]).filter(x=>x!==d.id);if(data.image===d.id)data.image=null;if(Array.isArray(data.episode_list))data.episode_list=data.episode_list.map(e=>Object.assign({},e,{art:e.art===d.id?null:e.art,docs:(e.docs||[]).filter(x=>x!==d.id)}));if(Array.isArray(data.phases))data.phases=data.phases.map(p=>Object.assign({},p,{docs:(p.docs||[]).filter(x=>x!==d.id)}));
   await P.rest('PATCH','records?id=eq.'+enc(r.id),{data},'return=minimal')}
  if(d.kind!=='link')await M.purgePublic(d.pp);
  await P.rest('DELETE','documents?id=eq.'+d.id,undefined,'return=minimal');
  if(d.sp)try{await P.del('docs-private',[d.sp])}catch(e){}});

 /* ---- manual backup / restore (ZIP with backup.json + the actual files) ---- */
 const CRC=(()=>{const t=new Uint32Array(256);for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xEDB88320^(c>>>1):c>>>1;t[n]=c>>>0}return t})();
 const crc32=u=>{let c=0xFFFFFFFF;for(let i=0;i<u.length;i++)c=CRC[(c^u[i])&255]^(c>>>8);return(c^0xFFFFFFFF)>>>0};
 async function zipWrite(entries){const parts=[],cen=[];let off=0;const te=new TextEncoder();
  for(const e of entries){const u=new Uint8Array(await e.blob.arrayBuffer()),nm=te.encode(e.name),crc=crc32(u);
   const h=new DataView(new ArrayBuffer(30));h.setUint32(0,0x04034b50,true);h.setUint16(4,20,true);h.setUint16(6,0x0800,true);h.setUint16(8,0,true);h.setUint16(10,0,true);h.setUint16(12,0x21,true);h.setUint32(14,crc,true);h.setUint32(18,u.length,true);h.setUint32(22,u.length,true);h.setUint16(26,nm.length,true);h.setUint16(28,0,true);
   const c=new DataView(new ArrayBuffer(46));c.setUint32(0,0x02014b50,true);c.setUint16(4,20,true);c.setUint16(6,20,true);c.setUint16(8,0x0800,true);c.setUint16(10,0,true);c.setUint16(12,0,true);c.setUint16(14,0x21,true);c.setUint32(16,crc,true);c.setUint32(20,u.length,true);c.setUint32(24,u.length,true);c.setUint16(28,nm.length,true);c.setUint32(42,off,true);
   parts.push(h.buffer,nm,u);cen.push(c.buffer,nm);off+=30+nm.length+u.length}
  const cs=cen.reduce((a,x)=>a+(x.byteLength!==undefined?x.byteLength:x.length),0),end=new DataView(new ArrayBuffer(22));
  end.setUint32(0,0x06054b50,true);end.setUint16(8,entries.length,true);end.setUint16(10,entries.length,true);end.setUint32(12,cs,true);end.setUint32(16,off,true);
  return new Blob([...parts,...cen,end.buffer],{type:'application/zip'})}
 function zipRead(buf){const v=new DataView(buf),u=new Uint8Array(buf),td=new TextDecoder();let e=-1;
  for(let i=buf.byteLength-22;i>=Math.max(0,buf.byteLength-65557);i--)if(v.getUint32(i,true)===0x06054b50){e=i;break}
  if(e<0)throw new Error('not a ZIP file');const n=v.getUint16(e+10,true);let p=v.getUint32(e+16,true);const out={};
  for(let k=0;k<n;k++){if(v.getUint32(p,true)!==0x02014b50)throw new Error('damaged ZIP directory');
   const meth=v.getUint16(p+10,true),crc=v.getUint32(p+16,true),cs=v.getUint32(p+20,true),us=v.getUint32(p+24,true),nl=v.getUint16(p+28,true),xl=v.getUint16(p+30,true),cl=v.getUint16(p+32,true),lo=v.getUint32(p+42,true);
   const name=td.decode(u.subarray(p+46,p+46+nl));p+=46+nl+xl+cl;
   if(meth!==0||cs!==us)throw new Error('unsupported ZIP (only backups made by this portal can be restored)');
   if(v.getUint32(lo,true)!==0x04034b50)throw new Error('damaged ZIP entry');const ds=lo+30+v.getUint16(lo+26,true)+v.getUint16(lo+28,true);
   const data=u.subarray(ds,ds+us);if(crc32(data)!==crc)throw new Error('checksum error in '+name);out[name]=data}
  return out}
 M.zip={write:zipWrite,read:zipRead,crc32};
 M.bk={busy:false,msg:'',ok:true};
 const bk=(t,ok,busy)=>{M.bk.msg=t;M.bk.ok=ok!==false;if(busy!==undefined)M.bk.busy=busy;const e=document.getElementById('bkmsg');if(e){e.textContent=t;e.className=M.bk.ok?'okmsg':'errmsg'}};
 const all=async path=>{const out=[];for(let o=0;;o+=1000){const r=await P.rest('GET',path+'&limit=1000&offset='+o);out.push(...r);if(r.length<1000)break}return out};
 const pathOk=p=>/^[0-9a-f-]{36}\/v\d+-[A-Za-z0-9._-]+$/.test(p);
 M.download=async()=>{if(M.bk.busy)return;bk('Preparing backup… (reading the database and downloading every file)',true,true);
  try{const [records,versions,masters,documents,audit]=await Promise.all([all('records?select=*&order=id'),all('record_versions?select=record_id,version,data,state,note,created_at&order=record_id,version'),all('master_lists?select=*&order=list_name,sort'),all('documents?select=*&order=created_at'),all('audit_log?select=*&order=id')]);
   const files=[],entries=[];
   for(const d of documents){if(d.external_url)continue;const a=[['private',d.storage_path]];if(d.public_path)a.push(['public',d.public_path]);
    for(const [bk2,p] of a){const blob=await P.dl(bk2==='private'?'docs-private':'docs-public',p);const buf=await blob.arrayBuffer();
     files.push({path:'files/'+bk2+'/'+p,size:buf.byteLength,sha256:await sha(buf)});entries.push({name:'files/'+bk2+'/'+p,blob:new Blob([buf])})}}
   documents.forEach(d=>delete d.created_by);
   const man={format:'mpu-backup-2',exported:new Date().toISOString(),project:P.url,note:'Private and Confidential material. Store offline. Restore with Admin > Backup & restore.',counts:{records:records.length,versions:versions.length,documents:documents.length,files:files.length,audit:audit.length},records,versions,masters,documents,audit,files};
   const zip=await zipWrite([{name:'backup.json',blob:new Blob([JSON.stringify(man)],{type:'application/json'})},...entries]);
   const a=document.createElement('a');a.href=URL.createObjectURL(zip);a.download='mpu-backup-'+man.exported.slice(0,10)+'.zip';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),60000);
   alog('Downloaded a backup');ADMIN.lastBackup=nowS();M.audit.unshift({id:0,at:man.exported,actor:M.me,action:'BACKUP',entity:'backup',entity_id:'',detail:{note:'downloaded in this browser'}});
   bk('Backup downloaded as '+a.download+' ('+records.length+' records, '+documents.length+' documents, '+files.length+' files, '+Math.round(zip.size/1024)+' KB). Keep it somewhere private.',true,false)}
  catch(e){bk('Backup failed: '+(e&&e.message||e)+'. Nothing was changed.',false,false)}}
 M.restoreFile=async input=>{const f=input.files[0];input.value='';if(!f||M.bk.busy)return;bk('Checking the backup…',true,true);
  try{if(f.size>400*1048576)throw new Error('larger than 400 MB (limit of this browser-based restore)');
   const z=zipRead(await f.arrayBuffer());if(!z['backup.json'])throw new Error('backup.json is missing');
   const man=JSON.parse(new TextDecoder().decode(z['backup.json']),(k,v)=>['__proto__','constructor','prototype'].includes(k)?undefined:v);
   if(!man||man.format!=='mpu-backup-2')throw new Error('this is not an MPU backup made by this portal');
   for(const k of ['records','versions','masters','documents','files'])if(!Array.isArray(man[k]))throw new Error('missing '+k);
   const FP={};for(const x of man.files){if(!x||typeof x.path!=='string'||!/^files\/(private|public)\//.test(x.path)||!pathOk(x.path.replace(/^files\/(private|public)\//,'')))throw new Error('unexpected file entry');
    const u=z[x.path];if(!u)throw new Error('file missing from the ZIP: '+x.path);if(u.length!==x.size||await sha(u.buffer.slice(u.byteOffset,u.byteOffset+u.length))!==x.sha256)throw new Error('file check failed: '+x.path);FP[x.path]=u}
   for(const d of man.documents){if(d&&d.external_url){if(!/^[0-9a-f-]{36}$/.test(d.id)||!/^https:\/\/[^\s]+$/i.test(d.external_url)||!['public','private','confidential'].includes(d.classification))throw new Error('invalid external link');continue}if(!d||!/^[0-9a-f-]{36}$/.test(d.id)||!pathOk(d.storage_path||'')||!FP['files/private/'+d.storage_path])throw new Error('a document has no stored file in the backup');
    if(d.published&&!FP['files/public/'+d.public_path])throw new Error('a published document has no public copy in the backup');if(!['public','private','confidential'].includes(d.classification))throw new Error('invalid file class')}
   for(const r of man.records)if(!r||typeof r.id!=='string'||typeof r.kind!=='string'||typeof r.data!=='object')throw new Error('invalid record');
   bk('',true,false);
   openDlg('Restore this backup?',`<div class="warnmsg">! This REPLACES everything now in the staging project with the backup from ${esc(man.exported||'an unknown date')}: ${man.records.length} record(s), ${man.versions.length} version(s), ${man.documents.length} document(s) and ${man.files.length} file(s). Records, lists, files and the public snapshot made after that date are lost. The audit log is kept and the restore is added to it. Download a fresh backup first if unsure.</div>`,
    [{label:'Cancel'},{label:'Restore',cls:'dngb',fn:()=>M.doRestore(man,FP)}])}
  catch(e){bk('Backup rejected: '+(e&&e.message||e)+'. Nothing was changed.',false,false)}}
 /* WP2-09: sequencing = private files -> database (atomic) -> public copies -> clean-up. No public copy is ever written before the database
    says it is published, and a failure before/at the database step removes everything this run created and any public object that has no
    published document row. Clean-up failures are reported explicitly, never swallowed. */
 M.listAll=async bucket=>{const out=[];for(const top of await P.list(bucket,'')){if(top.id){out.push(top.name);continue}for(const o of await P.list(bucket,top.name))out.push(top.name+'/'+o.name)}return out};
 M.reconcilePublic=async()=>{const rows=await P.rest('GET','documents?published=eq.true&select=public_path&limit=1000');const ok=new Set(rows.map(r=>r.public_path));
  const stale=(await M.listAll('docs-public')).filter(x=>!ok.has(x)),failed=[];
  for(let i=0;i<stale.length;i+=50)try{await P.del('docs-public',stale.slice(i,i+50))}catch(e){}
  for(const x of stale){let st=0;try{st=(await fetch(P.pubUrl(x),{cache:'no-store'})).status}catch(e){st=0}
   if(st===200)failed.push(x);else if(st===0){try{if((await M.listAll('docs-public')).includes(x))failed.push(x)}catch(e){failed.push(x)}}}
  return {removed:stale.length-failed.length,failed}};
 M.doRestore=(man,FP)=>{bk('Restoring… uploading private files',true,true);
  return M.job('Restoring the backup',async()=>{
   const mimeOfPath={};man.documents.forEach(d=>{mimeOfPath['files/private/'+d.storage_path]=d.mime;if(d.public_path)mimeOfPath['files/public/'+d.public_path]=d.mime});
   const strip=p=>p.replace(/^files\/(private|public)\//,'');
   const existing=new Set(await M.listAll('docs-private')),made=[];let res;
   /* WP2-09: revoke first. Every public object that the backup does not keep published is deleted and verified unreachable BEFORE the
      database may remove its publication. Copies are kept in memory so they can be put back if anything fails (publication state preserved). */
   const keepPub=new Set(man.documents.filter(d=>d.published).map(d=>d.public_path)),revoked=[];
   const republish=async()=>{const bad=[];for(const r of revoked)try{await P.put('docs-public',r.path,r.blob,r.type)}catch(x){bad.push(r.path)}return bad};
   bk('Restoring… revoking public files that the backup does not publish',true,true);
   try{const cur=(await M.listAll('docs-public')).filter(x=>!keepPub.has(x)&&!/(^|\/)\.emptyFolderPlaceholder$/.test(x));
    for(const path of cur){const blob=await P.dl('docs-public',path);await P.del('docs-public',[path]);revoked.push({path,blob,type:blob.type||'application/octet-stream'});
     let st=0;try{st=(await fetch(P.pubUrl(path),{cache:'no-store'})).status}catch(e){st=0}
     if(st===200)throw new Error('the public copy '+path+' is still reachable after deletion')}}
   catch(e){const bad=await republish();throw new Error('Restore aborted BEFORE any change because public files could not be revoked ('+(e&&e.message||e)+'). '+(bad.length?'These public copies could NOT be put back and must be re-published: '+bad.join(', '):'The previous publication state was preserved; run the restore again once Storage is available.'))}
   try{
    for(const p of Object.keys(FP).filter(x=>x.startsWith('files/private/'))){const path=strip(p);if(!existing.has(path))made.push(path);await P.put('docs-private',path,new Blob([FP[p]]),mimeOfPath[p]||mimeFor(p))}
    bk('Restoring… applying records and lists',true,true);
    res=await P.rpc('restore_snapshot',{p:{format:man.format,exported:man.exported,records:man.records,versions:man.versions,masters:man.masters,documents:man.documents}});
   }catch(e){
    const problems=[];
    {const rb=await republish();if(rb.length)problems.push('public copies revoked for this restore could NOT be put back (re-publish them): '+rb.join(', '))}
    for(let i=0;i<made.length;i+=50)try{await P.del('docs-private',made.slice(i,i+50))}catch(x){problems.push('private files could not be removed: '+made.slice(i,i+50).join(', '))}
    try{const rc=await M.reconcilePublic();if(rc.failed.length)problems.push('PUBLIC files may still be reachable and could not be removed: '+rc.failed.join(', '))}
    catch(x){problems.push('the public bucket could not be checked ('+(x&&x.message||x)+'): check it in the Supabase dashboard')}
    const err=new Error((e&&e.message||String(e))+(problems.length?' | Clean-up after the failed restore was NOT complete: '+problems.join(' | '):' | Clean-up completed: nothing from this attempt remains (no new private files, no unpublished public files).'));err.status=e&&e.status;throw err}
   bk('Restoring… publishing public copies',true,true);
   for(const p of Object.keys(FP).filter(x=>x.startsWith('files/public/')))await P.put('docs-public',strip(p),new Blob([FP[p]]),mimeOfPath[p]||mimeFor(p));
   bk('Restoring… removing files that are not in the backup',true,true);
   const keep=new Set(Object.keys(FP).filter(x=>x.startsWith('files/private/')).map(strip)),stale=(await M.listAll('docs-private')).filter(x=>!keep.has(x));
   for(let i=0;i<stale.length;i+=50)await P.del('docs-private',stale.slice(i,i+50));
   const rc=await M.reconcilePublic();if(rc.failed.length)throw new Error('Restore applied, but PUBLIC files that are no longer published could not be removed: '+rc.failed.join(', ')+'. Remove them in the Supabase dashboard (Storage > docs-public).');
   await M.loadAdmin();M.auditStale=true;return res})
  .then(res=>{bk('Restored '+res.records+' record(s) and '+res.documents+' document(s) from the backup of '+(man.exported||'unknown date')+'.',true,false);alog('Restored a backup');render()},
   e=>{bk('Restore did not complete: '+(e&&e.message||e),false,false);M.resync()})};
 M.backupPage=()=>{const b=M.bk;return `<div class="panel"><h2>Download a backup</h2><p style="font-size:14px">One ZIP file with <b>all records, version history, lists, document details, the audit log (for reference) and the actual files</b> (private masters and public copies). Nothing is backed up automatically on the Free plan: download one before every publish and at least weekly. The file contains Private and Confidential material, so keep it offline or in a private place and never put it in the public repository.</p><button class="btn" data-act="bk-download"${b.busy?' disabled':''}>Download backup (.zip)</button>${ADMIN.lastBackup?`<p class="note">Last backup downloaded in this session: ${esc(ADMIN.lastBackup)}</p>`:''}</div>
 <div class="panel" style="margin-top:16px"><h2>Restore from a backup</h2><div class="warnmsg">! Restoring replaces all records, lists, documents and files in this staging project with the contents of the backup. Use only a ZIP made by this page.</div><div class="fld"><label for="upbak">Choose a backup (.zip, up to 400 MB)</label><input id="upbak" type="file" accept=".zip,application/zip" data-bak="1"${b.busy?' disabled':''}></div></div>
 <div class="panel" style="margin-top:16px" aria-live="polite"><div id="bkmsg" class="${b.ok?'okmsg':'errmsg'}">${esc(b.msg)}</div></div>`};

 M.actions={
  'bk-download'(){M.download()},
  'bk-audit'(){M.loadAudit().then(()=>{if(location.hash==='#/admin/audit')render()}).catch(e=>M.fail('Loading the audit log',e))}};
 return M})();
const MBACT=MB.actions;
document.addEventListener('submit',e=>{const f=e.target.closest&&e.target.closest('[data-bkform]');if(f){e.preventDefault();MB.submit(f)}});
addEventListener('beforeunload',e=>{if(MB.on&&MB.busy>0){e.preventDefault();e.returnValue=''}});
/* keep numbering of a publish in step with the server */
{const _p=pushH;pushH=function(o,a,s){_p(o,a,s);if(s&&MB.sv&&MB.sv[o.id]){o.ver=MB.sv[o.id];o.history[0].v=MB.sv[o.id];delete MB.sv[o.id]}}}
{const _s=syncMasters;syncMasters=function(){_s();MB.pushMasters()}}
