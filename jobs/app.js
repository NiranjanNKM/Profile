'use strict'
const $=id=>document.getElementById(id), dialog=document.querySelector('dialog')
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
const stages=['New','Saved','Applied','Sent','Interview','Offer','Rejected','Skipped','Applying','Needs input','Check portal','Check Gmail']
const options=a=>a.map(x=>'<option>'+esc(x)+'</option>').join('')
const load=()=>JSON.parse(localStorage.scoutV1||'{}')
let db=load(), feed=[], page=0, scan, resume, client=localStorage.scoutClient||''
const today=()=>new Date().toISOString()
const fmt=t=>new Date(t).toLocaleString('en-IN',{dateStyle:'medium',timeStyle:'short',timeZone:'Asia/Kolkata'})+' IST'
const pretty=s=>({BoschGroup:'Bosch',inmobi:'InMobi',mongodb:'MongoDB',databricks:'Databricks',zscaler:'Zscaler'}[s]||s[0].toUpperCase()+s.slice(1))
function clean(s){
 const u=new URL(s)
 if(u.protocol!=='https:'||u.username||u.password)throw Error('Use a secure https job link.')
 if(/(^|\.)linkedin\.com$/.test(u.hostname)){
  const id=u.pathname.match(/\/jobs\/view\/(?:[^/]*-)?(\d+)/)?.[1]||u.searchParams.get('currentJobId')
  if(id&&/^\d+$/.test(id))return 'https://www.linkedin.com/jobs/view/'+id+'/'
 }
 for(const key of [...u.searchParams.keys()])if(/^(utm_|trk$|trackingId$|refId$|gh_src$)/i.test(key))u.searchParams.delete(key)
 return u.href
}
function save(j,status,note=j.note||'',extra={}){
 db=load()
 const old=db[j.url]||j
 const event={at:today(),status}
 db[j.url]={...old,status,note,events:[event,...old.events||[]],...extra}
 localStorage.scoutV1=JSON.stringify(db)
 render()
}
const icons=['M10 17a7 7 0 1 0 0-14 7 7 0 1 0 0 14m5-2 6 6','M6 3h12v18l-6-4-6 4Z','M3 10 21 3l-7 18-3-8-8-3Zm8 3L21 3','M3 6h18v15H3ZM3 11h18M8 3v5m8-5v5']
const tabs=[...document.querySelectorAll('nav button')]
function go(i,status='All statuses'){
 page=i; $('filter').value=status;$('query').value='';render()
}
tabs.forEach((b,i)=>b.onclick=()=>go(i))
$('filter').innerHTML=options(['All statuses',...stages])
for(const id of ['query','filter','order'])$(id).oninput=()=>render()
const score=j=>/data scien|applied scien|senior ai engineer|principal machine learning/i.test(j.title)?3:/machine learning|agentic|genai|nlp|vision/i.test(j.title)?2:1
function render(){
 tabs.forEach((b,i)=>b.classList.toggle('active',page===i))
 $('heading').textContent=['Job matches','Applications','Activity'][page]
 $('connection').textContent=client?'Approve each employer address and résumé before sending.':'Connect Gmail to send an application after you approve the recipient.'
 $('setup').textContent=client?'Email settings':'Set up Gmail'
 const records=Object.values(db), all=[...feed.filter(j=>!db[j.url]),...records]
 const count=s=>records.filter(j=>s.includes(j.status)).length
 const active=['Applied','Sent','Interview','Offer','Rejected','Applying','Needs input','Check portal','Check Gmail']
 const metrics=[['Matches',feed.length],['Saved',count(['Saved'])],['Applications',count(active)],['Interviews',count(['Interview'])]]
 $('stats').innerHTML=metrics.map(([name,n],i)=>'<button><i><svg width="23" height="23" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" fill="none"><path d="'+icons[i]+'"/></svg></i><span><b>'+n+'</b>'+name+'</span></button>').join('')
 ;[...$('stats').children].forEach((b,i)=>b.onclick=()=>go(i>=2?1:0,[undefined,'Saved',undefined,'Interview'][i]))
 const q=$('query').value.toLowerCase(), f=$('filter').value
 $('order').hidden=page!==0
 let jobs=(page===2?records.flatMap(j=>j.events.map(e=>({...j,...e}))):page===1?records.filter(j=>active.includes(j.status)):all)
 .filter(j=>(f==='All statuses'||j.status===f)&&(j.title+' '+j.company).toLowerCase().includes(q))
 .sort((a,b)=>page?(b.at||b.events[0].at).localeCompare(a.at||a.events[0].at):($('order').value==='Best fit'&&score(b)-score(a))||b.date.localeCompare(a.date))
 const groups=new Map()
 jobs.forEach(j=>{
  const key=page||j.status!=='New'?Symbol():JSON.stringify([j.title,j.company])
  if(!groups.has(key))groups.set(key,[])
  groups.get(key).push(j)
 })
 $('list').replaceChildren()
 for(const group of groups.values()){
  const j=group[0], row=document.createElement('article')
  row.className='row'
  row.innerHTML='<span class="mark">'+esc(j.company.slice(0,2).toUpperCase())+'</span><div><button class="title">'+esc(j.title)+'</button><div class="meta">'+esc(j.company)+' · '+esc(j.location)+' · '+esc(j.at?fmt(j.at):j.date)+'</div><small>'+esc(j.source||'Careers')+'</small><span class="tag">'+esc(j.status)+'</span>'+(group.length>1?' <small>'+group.length+' listings</small>':'')+'</div><button>'+(j.status==='New'?'Save':'Review')+'</button>'
  if(j.attempted&&j.status==='Applying')row.lastChild.textContent='Status'
  row.querySelector('.title').onclick=()=>detail(db[j.url]||j,group)
  row.lastChild.onclick=()=>j.status==='New'?save(j,'Saved'):detail(db[j.url]||j,group)
  if(j.reason&&!j.at){const note=document.createElement('p');note.textContent=j.reason;row.querySelector('div').append(note)}
  decisions(row,j,group)
  $('list').append(row)
 }
 if(!groups.size)$('list').innerHTML='<div class="card">'+(q||f!=='All statuses'?'No results for these filters.':page?'No records yet. Open a role to update its status.':'No matches available. Try a job board or add a listing.')+'</div>'
}
function modal(title,html,action,fn){
 $('modalTitle').textContent=title;$('fields').innerHTML=html;$('error').textContent=''
 $('submit').textContent=action;$('submit').hidden=!action
 $('form').onsubmit=async e=>{
  e.preventDefault();$('submit').disabled=true
  try{if(await fn()!==false)dialog.close()}catch(err){$('error').textContent=err.message}
  finally{$('submit').disabled=false}
 }
 dialog.showModal()
}
$('close').onclick=()=>dialog.close()
function detail(j,group=[j]){
 modal(j.company,'<h3>'+esc(j.title)+'</h3><p>'+esc(j.location)+' · '+esc(j.date)+'</p>'+
 (group.length>1?'<label>Listing ID<select id="variant">'+options(group.map(v=>v.url.match(/\d{5,}/g)?.pop()||v.url))+'</select></label>':'')+
 '<a href="'+esc(j.url)+'" target="_blank" rel="noopener noreferrer">Open listing & apply ↗</a><label>Status<select id="stage">'+options(stages.filter(s=>!['Sent','Check Gmail','Applying'].includes(s)||s===j.status))+'</select></label><label>Notes<textarea id="note" placeholder="Recruiter, interview dates, next steps…">'+esc(j.note)+'</textarea></label>'+
 (j.messageId?'<p>Gmail accepted · '+esc(j.to)+' · '+esc(j.messageId)+'</p>':j.attempted?'<p>'+esc(j.reason)+'</p>':j.pending?'<p>Check Gmail Sent for '+esc(j.to)+' before updating this record.</p>':'<button type="button" id="compose">Apply by email</button>')+
 '<p>Only mark Applied after submitting on the employer’s site.</p>', 'Save changes',()=>save(j,$('stage').value,$('note').value))
 $('stage').value=j.status
 if($('variant')){$('variant').selectedIndex=group.indexOf(j);$('variant').onchange=()=>detail(group[$('variant').selectedIndex],group)}
 if($('compose'))$('compose').onclick=()=>compose({...j,note:$('note').value})
}
function manual(url='',title='',company=''){
 modal('Add a job','<label>Listing URL<input type="url" required id="url" value="'+esc(url)+'"></label><label>Role<input required id="role" value="'+esc(title)+'"></label><label>Company<input required id="company" value="'+esc(company)+'"></label><label>Location<input required id="city" value="Bengaluru"></label>','Save listing',()=>{
 const url=clean($('url').value)
 if(db[url])throw Error('Already tracked. Search for '+db[url].title)
 save({url,title:$('role').value.trim(),company:$('company').value.trim()||'Employer',location:$('city').value,date:today().slice(0,10),source:new URL(url).hostname},'Saved');go(0,'Saved')
 })
}
$('add').onclick=()=>manual()
$('term').innerHTML=options(['Senior Data Scientist','Senior AI Engineer','Lead Data Scientist','Principal Data Scientist','Lead AI Engineer','Principal AI Engineer','Senior Machine Learning Engineer','Senior Applied Scientist'])
$('term').onchange=()=>{
 const t=$('term').value,k=encodeURIComponent(t),slug=t.toLowerCase().replaceAll(' ','-')
 $('links').innerHTML=[
 ['LinkedIn','in','#0a66c2','https://www.linkedin.com/jobs/search/?keywords='+k+'&location=Bengaluru%2C%20Karnataka%2C%20India'],
 ['Naukri','n','#365eef','https://www.naukri.com/'+slug+'-jobs-in-bangalore'],
 ['Indeed','i','#20429e','https://in.indeed.com/jobs?q='+k+'&l=Bengaluru%2C+Karnataka'],
 ['Google Jobs','G','#337453','https://www.google.com/search?q='+k+'+jobs+in+Bengaluru&udm=8']
 ].map(([name,initial,color,url])=>'<a target="_blank" rel="noopener noreferrer" href="'+url+'"><b style="background:'+color+'">'+initial+'</b>'+name+'</a>').join('')
}
$('term').onchange()
$('alerts').onclick=()=>{
 modal('Import job alerts','<p>Paste linked job titles copied from LinkedIn or Naukri alert emails, or enter one direct job URL per line. Only direct job links are imported. Verify titles and locations before applying.</p><label>Alert links<textarea id="paste" required></textarea></label>','Import links',()=>{
 const seen=new Set(), items=[]
 for(const line of $('paste').value.split('\n')){
  const match=line.match(/https:\/\/[^\s<>"]+/)
  if(!match)continue
  const url=clean(match[0]), u=new URL(url)
  if(!/(^|\.)linkedin\.com$/.test(u.hostname)||!u.pathname.startsWith('/jobs/view/')){
   if(!/(^|\.)naukri\.com$/.test(u.hostname)||!u.pathname.startsWith('/job-listings-'))continue
  }
  if(db[url]||seen.has(url))continue
  seen.add(url)
  items.push({title:line.replace(match[0],'').trim()||decodeURIComponent(u.pathname).replaceAll('-',' ').slice(1),company:u.hostname.includes('linkedin')?'LinkedIn':'Naukri',url,location:'Verify location',source:'Alert',date:today().slice(0,10)})
 }
 if(!items.length)throw Error('No new direct job links found. Use Add job for other links.')
 items.forEach(j=>save(j,'Saved'));go(0,'Saved')
 })
 $('paste').onpaste=e=>{
 const html=e.clipboardData.getData('text/html')
 if(!html)return
 const tmp=document.createElement('template');tmp.innerHTML=html
 const rows=[...tmp.content.querySelectorAll('a[href]')].filter(a=>/\/jobs\/view\/|\/job-listings-/.test(a.href)).map(a=>a.textContent.trim().replace(/\s+/g,' ')+' '+a.href)
 if(rows.length){e.preventDefault();$('paste').value+=rows.join('\n')+'\n'}
 }
}
$('backup').onclick=()=>{
 const link=document.createElement('a')
 link.href=URL.createObjectURL(new Blob([JSON.stringify(db)],{type:'application/json'}))
 link.download='scout-'+today().slice(0,10)+'.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
$('restore').onclick=()=>$('jsonFile').click()
$('jsonFile').onchange=async e=>{
 try{
 const data=JSON.parse(await e.target.files[0].text())
 for(const [key,v] of Object.entries(data)){
 if(clean(key)!==key||key!==v.url||!stages.includes(v.status)||!Array.isArray(v.events)||!v.events.length||!v.events.every(x=>typeof x.at==='string'&&Number.isFinite(Date.parse(x.at))&&stages.includes(x.status))||![v.company,v.title,v.date].every(x=>typeof x==='string'&&x))throw Error()
 }
 const merged={...data,...load()}
 localStorage.scoutV1=JSON.stringify(merged);db=merged;go(2)
 }catch{alert('Could not restore this backup. Choose a Scout JSON export.')}
 e.target.value=''
}
function settings(next){
 modal('Gmail settings','<p>Use a Google OAuth web client you control. In <a href="https://console.cloud.google.com/auth/clients" target="_blank" rel="noopener">Google Cloud</a>, enable Gmail API, add your Google account as a test user, and register the JavaScript origin <b>'+esc(location.origin)+'</b>. Use the client ID only. Leave blank to forget it.</p><label>Google web client ID<input id="client" placeholder="…apps.googleusercontent.com" value="'+esc(client)+'"></label><p>Google will ask for send permission when you apply. Scout cannot read your inbox. The PDF stays in memory until reload.</p>','Save settings',()=>{
 const id=$('client').value.trim()
 if(id&&!/^[\w-]+\.apps\.googleusercontent\.com$/.test(id))throw Error('Check the web client ID.')
 localStorage.scoutClient=client=id;render()
 if(next&&id){compose(next);return false}
 })
}
$('settings').onclick=$('setup').onclick=()=>settings()
const base64=bytes=>{
 let str=''
 for(let i=0;i<bytes.length;i+=8192)str+=String.fromCharCode(...bytes.slice(i,i+8192))
 return btoa(str)
}
const encode=s=>base64(new TextEncoder().encode(s))
function token(){
 return new Promise((resolve,reject)=>{
 const fail=()=>reject(Error('Gmail sign-in failed or was cancelled. Check your OAuth settings and allow popups.'))
 google.accounts.oauth2.initTokenClient({client_id:client,scope:'https://www.googleapis.com/auth/gmail.send',include_granted_scopes:false,callback:r=>r.access_token?resolve(r.access_token):fail(),error_callback:fail}).requestAccessToken({prompt:'select_account'})
 })
}
function compose(j){
 if(!client)return settings(j)
 const title=j.title.replace(/[\r\n]+/g,' ')
 modal('Email application','<p>'+esc(j.company)+' · '+esc(title)+'</p><p>Only send to an address the employer lists for applications. Verify the address, attachment and message.</p><label>Employer email<input type="email" required id="to"></label><label>Subject<input required maxlength="180" id="subject" value="Application – '+esc(title)+'"></label><label>Message<textarea required id="body">'+esc('Dear Hiring Team,\n\nI am applying for the '+title+' position at '+j.company+'. My work includes building and evaluating AI systems for retail, with experience in language models, computer vision and NLP. I have attached my résumé for your consideration.\n\nRole: '+j.url+'\nPortfolio: https://niranjannkm.github.io/Profile/\n\nRegards,\nNiranjan Kumar M')+'</textarea></label><label>Résumé PDF (up to 5 MB)<input id="pdf" type="file" accept=".pdf"></label><p id="filename"></p><label><input style="display:inline;width:auto" type="checkbox" required id="approve"> I approve this recipient and application for this listing.</label>', 'Approve & send via Gmail',async()=>{
 if(!window.google?.accounts?.oauth2)throw Error('Google sign-in has not loaded. Check your connection.')
 const to=$('to').value.trim(), body=$('body').value, subject=$('subject').value
 const file=resume
 if(!file||file.size>5242880||!file.name.toLowerCase().endsWith('.pdf'))throw Error('Choose a résumé PDF under 5 MB.')
 if(!/^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$/i.test(to))throw Error('Enter one employer address.')
 const auth=await token()
 const bytes=new Uint8Array(await file.arrayBuffer())
 if(String.fromCharCode(...bytes.slice(0,5))!=='%PDF-')throw Error('Invalid PDF.')
 const boundary=crypto.randomUUID(), fold=x=>x.match(/.{1,76}/g).join('\r\n')
 const subj=Array.from(subject).join('').match(/.{1,12}/gu).map(s=>'=?UTF-8?B?'+encode(s)+'?=').join('\r\n ')
 const raw=encode(['To: '+to,'Subject: '+subj,'MIME-Version: 1.0','Content-Type: multipart/mixed; boundary="'+boundary+'"','','--'+boundary,'Content-Type: text/plain; charset=UTF-8','Content-Transfer-Encoding: base64','',fold(encode(body)),'--'+boundary,'Content-Type: application/pdf; name="Resume.pdf"','Content-Disposition: attachment; filename="Resume.pdf"','Content-Transfer-Encoding: base64','',fold(base64(bytes)),'--'+boundary+'--',''].join('\r\n')).replaceAll('+','-').replaceAll('/','_').replace(/=+$/,'')
 const old=load()[j.url]
 if(old?.pending||old?.messageId)throw Error('Already sent or pending. Check Gmail.')
 save(j,'Check Gmail',j.note,{pending:true,to})
 try{
 const response=await fetch('https://gmail.googleapis.com/gmail/v1/users/me/messages/send',{method:'POST',headers:{Authorization:'Bearer '+auth,'Content-Type':'application/json'},body:JSON.stringify({raw})})
 if(!response.ok&&[400,401,403,429].includes(response.status)){
 save(j,j.status==='New'?'Saved':j.status,j.note,{pending:false,to})
 throw Error('Gmail rejected the request ('+response.status+'). Check access and quota.')
 }
 const result=await response.json()
 if(!response.ok||!result.id)throw Error()
 save(j,'Sent',j.note,{pending:false,messageId:result.id,to});go(1)
 }catch(e){throw Error(e.message.startsWith('Gmail rejected')?e.message:'Delivery uncertain. Check your Gmail Sent folder. Automatic retry is blocked.')}
 })
 $('filename').textContent=resume?.name||'No file selected'
 $('pdf').onchange=e=>{resume=e.target.files[0];$('filename').textContent=resume?.name||''}
 $('fields').oninput=e=>{if(e.target.id!=='approve')$('approve').checked=false}
 if(!window.google&&!$('gis')){
 const script=document.createElement('script');script.id='gis';script.src='https://accounts.google.com/gsi/client';script.onerror=()=>script.remove();document.head.append(script)
 }
}
$('health').onclick=()=>modal('Scan details',scan?'<p>Last successful scan · '+fmt(scan.time)+'</p><p>'+scan.jobs.length+' listings · '+(scan.sources-scan.failed.length)+' of '+scan.sources+' employer boards reached. '+esc(scan.failed.join(', '))+'</p><p>The full scan runs every six hours. While this tab is visible, Scout also checks four Greenhouse boards every five minutes. Dates reflect employer updates or publication. Ranking prioritizes data science, applied science and senior AI titles. Verify requirements and availability on the listing. Roles beyond the current scan remain in your history if saved.</p><a target="_blank" rel="noopener" href="https://github.com/NiranjanNKM/Profile/actions/workflows/bengaluru.yml">View scan logs ↗</a>':'<p>Unable to load the job feed. Refresh to try again.</p>')
async function refresh(){
 for(const src of ['https://raw.githubusercontent.com/NiranjanNKM/Profile/main/jobs/jobs.json','jobs.json']){
 try{
 const r=await fetch(src,{cache:'no-store',signal:AbortSignal.timeout(8000)})
 if(!r.ok)continue
 const data=await r.json()
 const live=await refreshEmployerBoards(data.jobs)
 feed=live.jobs.map(j=>({...j,url:clean(j.url),company:pretty(j.company),status:'New'}))
 scan=data
 const stale=Date.now()-Date.parse(scan.time)>12*3600000
 $('health').classList.toggle('warn',stale||!!scan.failed.length)
 $('health').textContent=(stale?'Delayed · ':'')+(scan.sources-scan.failed.length)+' boards · '+fmt(scan.time)
 if(live.count) $('health').textContent=live.count+' boards live · '+fmt(today())+' · Scan details'
 render();return
 }catch{}
 }
 $('health').className='warn';$('health').textContent='Feed unavailable · check scan'
}
window.onstorage=()=>{db=load();render()}
window.addEventListener('DOMContentLoaded',()=>{render();refresh();setInterval(()=>{if(!document.hidden)refresh()},300000)})
