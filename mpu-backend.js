/* MPU backend transport (staging). Dependency-free client for Supabase Auth (GoTrue) and PostgREST.
 * Holds NO secrets: it uses only the project URL and the PUBLISHABLE key from mpu-config.js.
 * Authority lives on the server: row-level security and aal2 checks decide what any token may read or write.
 * The access token is kept in sessionStorage (this tab only) so a reload does not force a new sign-in; it is a bearer token
 * and is NOT treated as security by itself. */
(function(){
'use strict';
var C=window.MPU_CONFIG;
if(!C||!C.url||!C.key){window.MPUB={on:false};return}
var SK='mpu.session',S=null,refreshing=null;
function load(){try{S=JSON.parse(sessionStorage.getItem(SK)||'null')}catch(e){S=null}}
function save(){try{if(S)sessionStorage.setItem(SK,JSON.stringify(S));else sessionStorage.removeItem(SK)}catch(e){}}
function b64(s){s=s.replace(/-/g,'+').replace(/_/g,'/');while(s.length%4)s+='=';return atob(s)}
function claims(t){try{return JSON.parse(b64(t.split('.')[1]))}catch(e){return {}}}
function setSession(j){S={access_token:j.access_token,refresh_token:j.refresh_token,exp:claims(j.access_token).exp||0};save();return S}
function fail(r,j){var m=(j&&(j.msg||j.message||j.error_description||j.error))||('HTTP '+r.status);var e=new Error(String(m));e.status=r.status;e.code=j&&(j.error_code||j.code);return e}
async function raw(path,o){
  o=o||{};var h={apikey:C.key};
  if(o.token)h.Authorization='Bearer '+o.token;
  if(o.body!==undefined)h['Content-Type']='application/json';
  if(o.prefer)h.Prefer=o.prefer;
  var r=await fetch(C.url+path,{method:o.method||'GET',headers:h,body:o.body!==undefined?JSON.stringify(o.body):undefined,cache:'no-store'});
  var t=await r.text(),j=null;if(t){try{j=JSON.parse(t)}catch(e){j=t}}
  if(!r.ok)throw fail(r,j);return j}
async function token(){
  if(!S)return null;
  if(S.exp-60>Date.now()/1000)return S.access_token;
  if(!refreshing)refreshing=raw('/auth/v1/token?grant_type=refresh_token',{method:'POST',body:{refresh_token:S.refresh_token}})
    .then(setSession).catch(function(e){S=null;save();throw e}).finally(function(){refreshing=null});
  await refreshing;return S?S.access_token:null}
async function auth(path,o){o=o||{};o.token=await token();return raw(path,o)}
async function bin(path,o){var h={apikey:C.key},t=await token();if(t)h.Authorization='Bearer '+t;if(o.type)h['Content-Type']=o.type;if(o.upsert)h['x-upsert']='true';
  var r=await fetch(C.url+path,{method:o.method||'GET',headers:h,body:o.body,cache:'no-store'});
  if(!r.ok){var x=await r.text(),j=null;try{j=JSON.parse(x)}catch(e){j=x}throw fail(r,j)}return r.blob()}
function enc(p){return p.split('/').map(encodeURIComponent).join('/')}
var B={on:true,url:C.url,
  signedIn:function(){return !!S},
  aal:function(){return S?(claims(S.access_token).aal||'aal1'):null},
  userId:function(){return S?claims(S.access_token).sub||null:null},
  restore:function(){load();return !!S},
  async signIn(email,password){var j=await raw('/auth/v1/token?grant_type=password',{method:'POST',body:{email:email,password:password}});setSession(j);return B.state()},
  async state(){var u=await auth('/auth/v1/user');var f=(u.factors||[]).filter(function(x){return x.factor_type==='totp'});
    return {email:u.email,aal:B.aal(),verified:f.filter(function(x){return x.status==='verified'}),unverified:f.filter(function(x){return x.status!=='verified'})}},
  async enroll(){var st=await B.state();
    for(var i=0;i<st.unverified.length;i++){try{await auth('/auth/v1/factors/'+st.unverified[i].id,{method:'DELETE'})}catch(e){}}
    var j=await auth('/auth/v1/factors',{method:'POST',body:{factor_type:'totp',issuer:'MPU Admin',friendly_name:'MPU authenticator '+new Date().toISOString().slice(0,19)}});
    return {id:j.id,qr:j.totp&&j.totp.qr_code,secret:j.totp&&j.totp.secret,uri:j.totp&&j.totp.uri}},
  async verify(factorId,code){var ch=await auth('/auth/v1/factors/'+factorId+'/challenge',{method:'POST',body:{}});
    var j=await auth('/auth/v1/factors/'+factorId+'/verify',{method:'POST',body:{challenge_id:ch.id,code:String(code).replace(/\s+/g,'')}});
    setSession(j);return B.aal()},
  async signOut(){try{if(S)await auth('/auth/v1/logout',{method:'POST',body:{}})}catch(e){}S=null;save()},
  /* PostgREST. Public (anon) reads send only the publishable key; admin calls add the user token. */
  async pub(path){return raw('/rest/v1/'+path)},
  async rest(method,path,body,prefer){return auth('/rest/v1/'+path,{method:method,body:body,prefer:prefer})},
  async rpc(fn,args){return auth('/rest/v1/rpc/'+fn,{method:'POST',body:args||{}})},
  /* Storage (standard Supabase Storage REST). Buckets: docs-private (admin only) and docs-public (published copies). */
  async put(bucket,path,blob,type){return bin('/storage/v1/object/'+bucket+'/'+enc(path),{method:'POST',body:blob,type:type||'application/octet-stream',upsert:true})},
  async dl(bucket,path){return bin('/storage/v1/object/authenticated/'+bucket+'/'+enc(path),{})},
  async copy(from,to){return auth('/storage/v1/object/copy',{method:'POST',body:{bucketId:'docs-private',sourceKey:from,destinationBucket:'docs-public',destinationKey:to}})},
  async del(bucket,paths){if(!paths.length)return;return auth('/storage/v1/object/'+bucket,{method:'DELETE',body:{prefixes:paths}})},
  async list(bucket,prefix){var out=[];for(var o=0;;o+=100){var r=await auth('/storage/v1/object/list/'+bucket,{method:'POST',body:{prefix:prefix,limit:100,offset:o,sortBy:{column:'name',order:'asc'}}});out=out.concat(r);if(r.length<100)break}return out},
  pubUrl:function(path){return C.url+'/storage/v1/object/public/docs-public/'+enc(path)}
};
load();window.MPUB=B;
})();
