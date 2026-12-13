/* ============ UAT-08 Series episodes ============
   Data: series.episode_list = [{id,no,special,title,desc,url,art,docs:[documentId],status:'draft'|'published'}] (array order = display order).
   Episodes are CHILD entries of the series record. Artwork and supporting documents are ordinary documents (same class / rights / publish / backup rules).
   The database decides what is public (private.public_data): only status 'published' episodes, https LinkedIn URL, published Public documents. */
const epList=r=>Array.isArray(r.episode_list)?r.episode_list:[];
const epRefs=r=>epList(r).flatMap(e=>[e.art,...(e.docs||[])]).filter(Boolean);
const newEid=()=>'ep-'+(window.crypto&&crypto.randomUUID?crypto.randomUUID():Math.random().toString(36).slice(2)+Date.now().toString(36));
const liOk=u=>{try{const s=String(u).trim(),x=new URL(s);return x.protocol==='https:'&&/^(www\.)?(linkedin\.com|lnkd\.in)$/i.test(x.hostname)&&!/\s/.test(s)}catch(e){return false}};
const epE=()=>{const E=ADMIN.edit;if(!Array.isArray(E.data.episode_list))E.data.episode_list=[];return E.data.episode_list};
const epDirty=()=>phDirty();
const epById=id=>epE().find(x=>x.id===id);
function epImgSrc(ep){const d=ep.art?DV(ep.art):null;if(!d||d.kind!=='image'||!docVis(d))return null;return d.url||(d.live&&d.live.url)||null}
function epCard(ep,review){
 const src=epImgSrc(ep),t=String(ep.title||'').trim()||'Untitled episode';
 const li=liOk(ep.url)?`<a class="chip" href="${esc(ep.url)}" target="_blank" rel="noopener noreferrer">Read on LinkedIn</a>`:'';
 const ds=(ep.docs||[]).map(DV).filter(d=>d&&docVis(d)).map(d=>d.kind==='link'?(urlOk(d.ext)?`<a class="chip" href="${esc(d.ext)}" target="_blank" rel="noopener noreferrer">🌐 View Online: ${esc(d.name)}</a>`:''):`<a class="chip" href="#/doc/${d.id}">View document: ${esc(d.name)}</a>`).join('');
 return `<article class="epc" data-epid="${esc(ep.id)}">${src?`<button type="button" class="epimg" data-act="ex-zoom" data-src="${esc(src)}" data-t="${esc(t)}" aria-label="View full image: ${esc(t)}"><img src="${esc(src)}" alt="${esc(t)} artwork" loading="lazy"></button>`:''}
 <div class="epb">${ep.no?`<div class="eyebrow">${esc(ep.no)}</div>`:''}<h4>${esc(t)}${review?` <span class="badge ${ep.status==='published'?'ok':''}">${ep.status==='published'?'Published':'Draft, not public'}</span>`:''}</h4>${ep.desc?`<p>${esc(ep.desc)}</p>`:''}${li||ds?`<div class="row">${li}${ds}</div>`:''}</div></article>`}
function episodesPanel(r){
 const L=epList(r).filter(e=>e&&(MODE==='review'||(e.status===undefined||e.status==='published')));
 if(!L.length)return MODE==='review'?`<div class="panel" style="margin-top:14px"><h3>Episodes</h3><p>No episodes yet. Add them in the Admin editor of this series.</p></div>`:'';
 return `<div class="panel epl" style="margin-top:14px"><h3>Episodes</h3>${REV('<p class="note" style="font-size:12.5px">Owner review: Draft episodes are shown here with a badge. Visitors see only Published episodes.</p>')}<div class="epcards">${L.map(e=>epCard(e,MODE==='review')).join('')}</div></div>`}
function epStrip(d,id){if(!d||!Array.isArray(d.episode_list))return;d.episode_list.forEach(e=>{if(e.art===id)e.art=null;e.docs=(e.docs||[]).filter(x=>x!==id)})}
function epxValidate(c,d,er){if(c!=='series')return;const L=epList(d);if(L.length>200)er.push('A series can have at most 200 episodes.');const seen=new Set();
 L.forEach((e,i)=>{const n='Episode '+(i+1)+': ';if(!String(e.title||'').trim())er.push(n+'a title is required.');else if(String(e.title).length>200)er.push(n+'the title is too long (maximum 200 characters).');
  if(String(e.no||'').length>40)er.push(n+'the episode number is too long (maximum 40 characters).');if(String(e.desc||'').length>600)er.push(n+'the description is too long (maximum 600 characters).');
  if(String(e.url||'').trim()&&!liOk(e.url))er.push(n+'the LinkedIn link must be an https://www.linkedin.com or https://lnkd.in address.');
  if(!e.id||seen.has(e.id))er.push(n+'internal id missing or duplicated.');seen.add(e.id);if(e.art&&!DOCS[e.art])er.push(n+'the artwork file no longer exists.');(e.docs||[]).forEach(x=>{if(!DOCS[x])er.push(n+'a supporting document no longer exists.')})})}
function epNewer(rec,e){if(!rec||rec.status!=='published'||e.status!=='published')return false;const lv=(rec.live&&Array.isArray(rec.live.episode_list)?rec.live.episode_list:[]).find(x=>x.id===e.id);if(!lv)return false;return MB.norm(MB.pubOf('episode_list',[e])[0])!==MB.norm(lv)}
function epStatusBadge(d,rec,e){if(e.status!=='published')return '<span class="badge">Draft</span>';
 if(!rec||rec.status!=='published')return '<span class="badge pl">Marked published · goes live with the series</span>';
 const lv=(rec.live&&Array.isArray(rec.live.episode_list)?rec.live.episode_list:[]).find(x=>x.id===e.id);if(!lv)return '<span class="badge pl">Marked published · not live yet</span>';
 const cur=MB.pubOf('episode_list',[e])[0];return MB.norm(cur)===MB.norm(lv)?'<span class="badge ok">Published</span>':'<span class="badge pl">Published · newer saved content not yet published</span>'}
/* One supporting document of an episode: the same controls as a phase document (title, description, class, preview, replace, publish/unpublish, delete) plus order and detach. */
function epDocRow(e,x,k,n){const eid=esc(e.id);
 return `<tr><td><input data-dt="${x.id}" type="text" aria-label="Document title" value="${esc(x.name)}" maxlength="150"><input data-dd="${x.id}" type="text" aria-label="Document description" placeholder="Description (optional)" value="${esc(x.desc||'')}" maxlength="600" style="margin-top:4px"><small>${dtype(x)} · ${kb(x.size)} · v${x.version}${x.missing?' · <span class="badge no">file missing: re-upload</span>':''}</small></td><td>${visSel(x)}<br>${aBadgeR(x)}</td><td class="acts"><button type="button" class="chip" data-act="doc-preview" data-id="${x.id}">Preview</button><label class="chip">Replace<input type="file" hidden data-up="replace:${x.id}" accept=".pdf,.png,.jpg,.jpeg,.webp"></label>${x.status==='published'?`${x.pending?`<button type="button" class="chip" data-act="docpub" data-id="${x.id}">Publish new version</button>`:''}<button type="button" class="chip" data-act="docunpub" data-id="${x.id}">Unpublish</button>`:`<button type="button" class="chip" data-act="docpub" data-id="${x.id}">Publish</button>`}<button type="button" class="chip" data-act="ex-docup" data-eid="${eid}" data-id="${x.id}"${k===0?' disabled':''} aria-label="Move document up">↑</button><button type="button" class="chip" data-act="ex-docdown" data-eid="${eid}" data-id="${x.id}"${k===n-1?' disabled':''} aria-label="Move document down">↓</button><button type="button" class="chip" data-act="ex-docdel" data-eid="${eid}" data-id="${x.id}">Detach</button><button type="button" class="chip dng" data-act="doc-remove" data-id="${x.id}">Delete file</button></td></tr>`}
function episodesEditor(d,rec){const L=Array.isArray(d.episode_list)?d.episode_list:[];const E=ADMIN.edit;
 const lib=Object.values(DOCS);
 const row=(e,i)=>{const art=e.art?DOCS[e.art]:null,src=art&&(art.url||(art.live&&art.live.url));
  const free=lib.filter(x=>!(e.docs||[]).includes(x.id)&&x.id!==e.art);
  const docs=(e.docs||[]).map(i2=>DOCS[i2]).filter(Boolean);
  return `<div class="epx" data-eid="${esc(e.id)}"><div class="row" style="margin:0 0 8px"><b>Episode ${i+1}</b> ${epStatusBadge(d,rec,e)}
   <span class="acts"><button type="button" class="chip" data-act="ex-up" data-eid="${esc(e.id)}"${i===0?' disabled':''} aria-label="Move episode ${i+1} up">↑</button><button type="button" class="chip" data-act="ex-down" data-eid="${esc(e.id)}"${i===L.length-1?' disabled':''} aria-label="Move episode ${i+1} down">↓</button><button type="button" class="chip" data-act="ex-prev" data-eid="${esc(e.id)}">Preview</button>${e.status==='published'?`${epNewer(rec,e)?`<button type="button" class="chip" data-act="ex-pub" data-eid="${esc(e.id)}">Publish changes…</button>`:''}<button type="button" class="chip" data-act="ex-unpub" data-eid="${esc(e.id)}">Unpublish</button>`:`<button type="button" class="chip" data-act="ex-pub" data-eid="${esc(e.id)}">Publish…</button>`}<button type="button" class="chip dng" data-act="ex-del" data-eid="${esc(e.id)}">Delete</button></span></div>
   <div class="fld"><label>Episode number or label</label><input data-xno="${esc(e.id)}" type="text" maxlength="40" placeholder="EP01 or Special EP01" value="${esc(e.no||'')}"> <label class="chk"><input type="checkbox" data-xsp="${esc(e.id)}"${e.special?' checked':''}> Special episode</label></div>
   <div class="fld"><label>Episode title <span class="req">required</span></label><input data-xt="${esc(e.id)}" type="text" maxlength="200" value="${esc(e.title||'')}"></div>
   <div class="fld"><label>Short description</label><textarea data-xd="${esc(e.id)}" rows="2" maxlength="600">${esc(e.desc||'')}</textarea></div>
   <div class="fld"><label>LinkedIn link (https, add only when confirmed)</label><input data-xu="${esc(e.id)}" type="url" placeholder="https://www.linkedin.com/… or https://lnkd.in/…" value="${esc(e.url||'')}"></div>
   <div class="fld"><label>Episode artwork (shown uncropped)</label><div class="row" style="margin:0;align-items:center">${src?`<img src="${esc(src)}" alt="Artwork of episode ${i+1}" style="max-width:120px;max-height:120px;object-fit:contain;border-radius:6px">`:'<span class="na">No artwork yet.</span>'}<label class="chip">${art?'Replace artwork':'Upload artwork'}<input type="file" hidden data-up="${art?'replace:'+art.id:'ep-art:'+esc(e.id)}" accept=".png,.jpg,.jpeg,.webp"></label>${art?`<button type="button" class="chip" data-act="doc-preview" data-id="${art.id}">View</button><button type="button" class="chip" data-act="ex-artclr" data-eid="${esc(e.id)}">Remove artwork</button> ${aBadgeR(art)}`:''}</div></div>
   <div class="fld"><label>Supporting documents (optional)</label>${docs.length?`<div class="tablewrap"><table><thead><tr><th>Title and description</th><th>Class · status</th><th>Actions</th></tr></thead><tbody>${docs.map((x,k)=>epDocRow(e,x,k,docs.length)).join('')}</tbody></table></div>`:'<p class="na" style="margin:0 0 6px">None.</p>'}
    <div class="row" style="margin:0"><label class="chip">Upload document<input type="file" hidden data-up="ep-doc:${esc(e.id)}" accept=".pdf,.png,.jpg,.jpeg,.webp"></label>${free.length?`<select data-xdl="${esc(e.id)}" aria-label="Attach an existing library file"><option value="">Attach from library…</option>${free.map(x=>`<option value="${x.id}">${esc(x.name)}</option>`).join('')}</select>`:''}</div></div></div>`};
 return `<div class="panel" id="expanel" style="margin-top:16px"><h2>Episodes</h2><p style="font-size:13.5px;color:var(--mute)">Each episode has its own artwork, number, title, description, LinkedIn link and Draft / Published status. Publishing an episode does not publish anything else, and publishing the series never publishes a Draft episode. Press “Save draft” to keep edits; an episode can be published only after it is saved.</p>
 ${L.length?L.map(row).join(''):'<p class="na">No episodes yet.</p>'}<button type="button" class="chip" data-act="ex-add">+ Add episode</button></div>`}
function epUploaded(spec,id,c){if(!/^ep-(art|doc):/.test(spec)||!ADMIN.edit)return;const ep=epById(spec.slice(7));if(!ep)return;const d=DOCS[id];
 if(spec.startsWith('ep-art:')){ep.art=id;d.vis='public';MB.docClass(d,false)}else{ep.docs=ep.docs||[];ep.docs.push(id)}epDirty()}
window.addEventListener('input',e=>{const t=e.target,s=t.dataset||{};if(!ADMIN.edit||!(s.xno||s.xt||s.xd||s.xu))return;const ep=epById(s.xno||s.xt||s.xd||s.xu);if(!ep)return;
 if(s.xno!==undefined)ep.no=t.value;else if(s.xt!==undefined)ep.title=t.value;else if(s.xd!==undefined)ep.desc=t.value;else ep.url=t.value.trim();epDirty()});
window.addEventListener('change',e=>{const t=e.target,s=t.dataset||{};if(!ADMIN.edit)return;
 if(s.xsp!==undefined){const ep=epById(s.xsp);if(ep){ep.special=t.checked;epDirty()}}
 if(s.xdl!==undefined&&t.value){const ep=epById(s.xdl);if(ep&&DOCS[t.value]){ep.docs=ep.docs||[];ep.docs.push(t.value);epDirty();render()}}});
const epPubDocs=ep=>[ep.art,...(ep.docs||[])].filter(Boolean).map(i=>DOCS[i]).filter(d=>d&&d.vis==='public'&&(d.status!=='published'||d.pending));
function epSaved(){const E=ADMIN.edit;if(E.dirty){openDlg('Save the series first','<p>Episode publication works on the saved version. Press “Save draft”, then publish or unpublish the episode.</p>',[{label:'Close'}]);return null}
 return allRecs('series').find(x=>x.id===E.id)||null}
function epRefresh(msg){MB.loadAdmin().then(()=>{ADMIN.edit=null;ADMIN.flash=msg;render()}).catch(e=>MB.fail('Refreshing after the episode change',e))}
function epActs(){return {
 'ex-add'(){epE().push({id:newEid(),no:'',special:false,title:'',desc:'',url:'',art:null,docs:[],status:'draft'});epDirty();render()},
 'ex-up'(b){const L=epE(),i=L.findIndex(x=>x.id===b.dataset.eid);if(i>0){[L[i-1],L[i]]=[L[i],L[i-1]];epDirty()}render()},
 'ex-down'(b){const L=epE(),i=L.findIndex(x=>x.id===b.dataset.eid);if(i>=0&&i<L.length-1){[L[i+1],L[i]]=[L[i],L[i+1]];epDirty()}render()},
 'ex-artclr'(b){const ep=epById(b.dataset.eid);if(ep){ep.art=null;epDirty();render()}},
 'ex-docup'(b){const ep=epById(b.dataset.eid);if(ep){const a=ep.docs||[],i=a.indexOf(b.dataset.id);if(i>0){[a[i-1],a[i]]=[a[i],a[i-1]];epDirty()}}render()},
 'ex-docdown'(b){const ep=epById(b.dataset.eid);if(ep){const a=ep.docs||[],i=a.indexOf(b.dataset.id);if(i>=0&&i<a.length-1){[a[i+1],a[i]]=[a[i],a[i+1]];epDirty()}}render()},
 'ex-docdel'(b){const ep=epById(b.dataset.eid);if(ep){ep.docs=(ep.docs||[]).filter(x=>x!==b.dataset.id);epDirty();render()}},
 'ex-zoom'(b){openDlg(esc(b.dataset.t||'Artwork'),`<img src="${esc(b.dataset.src)}" alt="${esc(b.dataset.t||'Artwork')}" style="max-width:100%;height:auto;display:block;margin:auto">`,[{label:'Close'}])},
 'ex-prev'(b){const ep=epById(b.dataset.eid);if(!ep)return;const keep=MODE;MODE='review';let h;try{h=epCard(ep,true)}finally{MODE=keep}
  openDlg('Preview: '+esc(ep.title||'Untitled episode'),`<div class="epcards">${h}</div><p class="note" style="font-size:12.5px">Preview of the unsaved editor content as the owner review shows it. ${ep.status==='published'?'Visitors see the published version.':'This episode is Draft and not visible to visitors.'}</p>`,[{label:'Close'}])},
 'ex-del'(b){const ep=epById(b.dataset.eid);if(!ep)return;const E=ADMIN.edit,live=ep.status==='published'&&MB.on&&E.id;
  openDlg('Delete episode “'+esc(ep.title||'Untitled')+'”?',`<p>${live?'This episode is Published. It is unpublished first, then removed from the series.':'The episode is removed from the series.'} Its artwork and documents stay in the library. Press “Save draft” afterwards to keep the change.</p>`,
  [{label:'Cancel'},{label:'Delete episode',cls:'dngb',fn:()=>{const done=()=>{const L=epE(),i=L.findIndex(x=>x.id===ep.id);if(i>=0)L.splice(i,1);epDirty();render()};
   if(!live){done();return}const rec=allRecs('series').find(x=>x.id===E.id);if(!rec){done();return}
   MB.run('Unpublishing episode',()=>MB.epStatus(rec,ep.id,'draft',ep.art&&DOCS[ep.art]&&DOCS[ep.art].status==='published'?[DOCS[ep.art]]:[]),()=>{ep.status='draft';alog('Unpublished episode “'+ep.title+'” before deleting it');done()})}}])},
 'ex-pub'(b){const rec=epSaved();if(!rec)return;const ep=epById(b.dataset.eid),L=epPubDocs(ep),blk=[];
  if(!String(ep.title||'').trim())blk.push('The episode needs a title.');if(String(ep.url||'').trim()&&!liOk(ep.url))blk.push('The LinkedIn link is not valid.');
  const hid=[ep.art,...(ep.docs||[])].filter(Boolean).map(i=>DOCS[i]).filter(d=>d&&d.vis!=='public');
  openDlg('Publish episode “'+esc(ep.title||'Untitled')+'”?',`${blk.map(x=>`<div class="errmsg">✕ ${esc(x)}</div>`).join('')}<p>${rec.status==='published'?'The episode becomes visible on the live Series page now.':'The series is not published yet: the episode is marked Published and becomes visible when you publish the series.'} Other episodes are not affected.</p>
   <ul>${ep.art?`<li>Artwork: ${esc(DOCS[ep.art]?DOCS[ep.art].name:'missing')} — ${L.includes(DOCS[ep.art])?'will be published':(DOCS[ep.art]&&DOCS[ep.art].status==='published'?'already published':'not Public, stays hidden')}</li>`:'<li>No artwork.</li>'}${ep.url?'<li>LinkedIn link will be public.</li>':'<li>No LinkedIn link yet.</li>'}${(ep.docs||[]).length?`<li>${L.filter(x=>x.id!==ep.art).length} supporting document(s) will be published; ${hid.filter(x=>x.id!==ep.art).length} not Public stay hidden.</li>`:''}</ul>
   <label class="chk"><input type="checkbox" id="pubok"${blk.length?' disabled':''}> I approve this episode, its artwork and the listed documents for public release.</label>`,
  [{label:'Cancel'},{label:'Publish episode',cls:'okb',dis:true,fn:()=>MB.run('Publishing episode',()=>MB.epStatus(rec,ep.id,'published',L),()=>{alog('Published episode “'+ep.title+'”');epRefresh('Episode published.')})}]);
  const ok=document.getElementById('pubok'),bt=document.querySelector('#dlgbtns [data-b="1"]');ok.onchange=()=>{bt.disabled=!ok.checked||blk.length>0}},
 'ex-unpub'(b){const rec=epSaved();if(!rec)return;const ep=epById(b.dataset.eid),art=ep.art&&DOCS[ep.art]&&DOCS[ep.art].status==='published'?[DOCS[ep.art]]:[];
  openDlg('Unpublish episode “'+esc(ep.title||'Untitled')+'”?',`<p>The episode disappears from the public Series page immediately${art.length?' and its artwork file is removed from public storage':''}. Supporting documents keep their own publication status; unpublish them in the library if they must also be withdrawn. Nothing is deleted.</p>`,
  [{label:'Cancel'},{label:'Unpublish',cls:'dngb',fn:()=>MB.run('Unpublishing episode',()=>MB.epStatus(rec,ep.id,'draft',art),()=>{alog('Unpublished episode “'+ep.title+'”');epRefresh('Episode unpublished.')})}])}
}}
