const fields={first:'First name',last:'Last name',email:'Email',linkedin:'LinkedIn profile',website:'Website',ctc:'Current CTC (include unit and currency)',notice:'Notice period'}
let profile=JSON.parse(sessionStorage.scoutAnswers||'{}')
function supported(j){
 return /^https:\/\/job-boards\.greenhouse\.io\/[a-z0-9_-]+\/jobs\/\d+$/i.test(j.url)
}
function reasonFor(j){
 if(/data scien|applied scien/i.test(j.title))return 'Matches your data science or applied science target.'
 if(/senior ai engineer|machine learning engineer|agentic ai/i.test(j.title))return 'Matches your AI engineering target.'
 return 'Check the role and location against your preferences.'
}
function helperReady(){return document.documentElement.dataset.scoutHelper==='1'}
function installInfo(){
 return '<details '+(helperReady()?'':'open')+'><summary>'+(helperReady()?'Chrome helper connected':'Install the Chrome helper once')+'</summary><p><a href="scout-helper.zip" download>Download helper ZIP</a> · <a href="https://github.com/NiranjanNKM/Profile/tree/main/jobs/helper" target="_blank" rel="noopener">Source code</a></p><p>Unzip the file. Open chrome://extensions on desktop, enable Developer mode, choose Load unpacked, select the extracted folder and reload this dashboard. The helper runs on Scout and approved Greenhouse jobs.</p></details>'
}
function answersForm(next){
 modal('Application profile','<p>These values stay in this browser tab for this session. The PDF stays in memory until reload. Only enter details you want to share with an approved employer.</p>'+
 Object.entries(fields).map(([id,label])=>'<label>'+label+'<input id="answer-'+id+'" type="'+(id==='email'?'email':id==='website'||id==='linkedin'?'url':'text')+'" '+(['first','last','email'].includes(id)?'required':'')+' value="'+esc(profile[id]||'')+'"></label>').join('')+
 '<label>Résumé PDF · up to 5 MB<input type="file" accept=".pdf" id="cv"></label><p>'+esc(resume?.name||'No file selected')+'</p>'+installInfo(),'Save profile',async()=>{
 const file=$('cv').files[0]||resume
 if(!file||file.size>5242880||await file.slice(0,5).text()!=='%PDF-')throw Error('Select a PDF up to 5 MB.')
 resume=file
 profile=Object.fromEntries(Object.keys(fields).map(k=>[k,$('answer-'+k).value.trim()]))
 sessionStorage.scoutAnswers=JSON.stringify(profile)
 if(next){await decide(next);return false}
 })
}
function trackPortal(j){
 save(j,'Needs input',j.note,{reason:'Complete the application on the employer site, then record the result.'})
 dialog.close()
 window.open(j.url,'_blank','noopener,noreferrer')
 go(1)
}
async function decide(j,group=[j]){
 const current=load()[j.url]||j
 if(!['New','Saved','Skipped'].includes(current.status)||current.pending||current.messageId||current.attempted)return detail(current)
 const auto=supported(j),ready=auto&&helperReady()&&profile.email&&resume
 const badge=auto?'Greenhouse · assisted submission':'Employer website · manual submission'
 modal('Apply to '+j.company+'?','<h3>'+esc(j.title)+'</h3><p>'+esc(j.location)+' · '+badge+'</p>'+
 (group.length>1?'<label>Choose one listing<select id="chooseListing">'+options(group.map(v=>v.url.match(/\d{5,}/g)?.pop()||v.url))+'</select></label>':'')+
 '<p><a href="'+esc(j.url)+'" target="_blank" rel="noopener noreferrer">Read job description ↗</a></p>'+
 (auto?installInfo()+'<p>The helper can fill matching fields and click Submit application. If there are extra questions, finish in the employer tab. Check the job terms before approving.</p><button id="editProfile" type="button">Application profile</button>':'<p>Scout can track this application. You must complete and submit it on '+esc(new URL(j.url).hostname)+'.</p>')+
 (ready?'<section class="review">'+Object.entries(fields).filter(([id])=>profile[id]).map(([id,label])=>'<div><b>'+label+'</b> '+esc(profile[id])+'</div>').join('')+'<div><b>Résumé</b> '+esc(resume.name)+'</div></section><button type="button" class="primary" id="runScout" disabled>Approve & auto-submit</button>':'')+
 '<div class="choices"><button type="button" id="portal">Continue on site</button><button type="button" id="mailJob">Apply by email</button></div><p>Use email only if the employer provides an application address.</p>')
 if($('chooseListing')){
  $('chooseListing').selectedIndex=group.indexOf(j)
  $('chooseListing').onchange=()=>decide(group[$('chooseListing').selectedIndex],group)
 }
 $('portal').onclick=()=>trackPortal(j)
 $('mailJob').onclick=()=>compose(j)
 if(auto)$('editProfile').onclick=()=>answersForm(j)
 if(!ready)return
 const button=$('runScout')
 button.dataset.request=JSON.stringify({url:j.url,title:j.title,company:j.company,answers:profile,pdf:base64(new Uint8Array(await resume.arrayBuffer()))})
 button.disabled=false
 button.onclick=e=>{
  if(!e.isTrusted||!button.dataset.running)return
  button.disabled=true
  delete button.dataset.request
  save(j,'Applying',j.note,{attempted:true,reason:'Keep both tabs open. If interrupted, check the employer site before retrying.'})
  dialog.close();$('fields').replaceChildren();go(1)
 }
}
document.addEventListener('scout-result',e=>{
 const {url,status,reason}=JSON.parse(e.detail),j=load()[url]
 if(j?.status==='Applying'&&['Applied','Needs input','Check portal'].includes(status))save(j,status,j.note,{reason})
})
function decisions(row,j,group){
 if(page===0 && (!['New','Saved','Skipped'].includes(j.status)||j.attempted||j.pending||j.messageId)){
  const reopen=document.createElement('a')
  reopen.href=j.url
  reopen.target='_blank'
  reopen.rel='noopener noreferrer'
  reopen.className='btn'
  reopen.textContent=['Applied','Sent','Rejected','Offer','Interview'].includes(j.status)?'Apply again ↗':'Reopen listing ↗'
  row.append(reopen)
  return
 }
 if(page===2||!['New','Saved','Skipped'].includes(j.status)||j.attempted||j.messageId||j.pending)return
 const actions=document.createElement('section')
 actions.className='actions'
 const extra=document.createElement('p')
 extra.textContent=reasonFor(j)+' '+(supported(j)?'Greenhouse helper available.':'Submit on site or by email.')
 row.querySelector('div').append(extra)
 const saveBtn=row.lastChild
 row.append(actions)
 const apply=document.createElement('button')
 apply.className='primary';apply.textContent='Apply'
 apply.onclick=()=>decide(j,group)
 actions.append(apply,saveBtn)
 const skip=document.createElement('button')
 skip.textContent=group.length>1?'Skip '+group.length:'Skip'
 skip.onclick=()=>group.forEach(v=>save(v,'Skipped'))
 actions.append(skip)
}
$('profile').onclick=()=>answersForm()
$('install').innerHTML=installInfo()
dialog.addEventListener('close',()=>{if(!dialog.open)$('fields').replaceChildren()})
new MutationObserver(()=>{$('install').innerHTML=installInfo()}).observe(document.documentElement,{attributes:true,attributeFilter:['data-scout-helper']})
