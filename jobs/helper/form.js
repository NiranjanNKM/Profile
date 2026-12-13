// These functions execute in an isolated world on a single approved tab.
async function fillApplication({url,title,company,answers,pdf}){
 const pause=reason=>({reason})
 const wait=ms=>new Promise(r=>setTimeout(r,ms))
 const normalize=x=>x.toLowerCase().replace(/[^a-z0-9]/g,'')
 const matches=()=>location.href===url && normalize(document.querySelector('h1')?.innerText||'')===normalize(title) &&
   normalize(document.title).endsWith('at'+normalize(company))
 const form=document.querySelector('form#application-form')
 if(!form||!matches()||form.action!==url)return pause('Check the company, role and application form. No data entered.')
 const labels={'first name':'first','last name':'last','email':'email','phone':'phone','linkedin profile':'linkedin','website':'website','current ctc':'ctc','notice period':'notice'}
 const entered=[]
 for(const field of form.querySelectorAll('input')){
  const label=(field.getAttribute('aria-label')||'').toLowerCase().trim()
  const key=Object.hasOwn(labels,label)&&labels[label]
  if(!key||!answers[key]||!field.offsetWidth||field.disabled||field.readOnly||!['text','tel','url','email'].includes(field.type)||field.role==='combobox')continue
  if(field.value&&field.value!==answers[key])return pause('Review the existing '+label+' value.')
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(field,answers[key])
  field.dispatchEvent(new Event('input',{bubbles:true}))
  field.dispatchEvent(new Event('change',{bubbles:true}))
  entered.push([field,answers[key]])
 }
 const resume=form.querySelector('input#resume[type=file]')
 if(!resume||resume.files.length||!matches())return pause('Attach or verify your résumé on the form.')
 const file=new File([Uint8Array.from(atob(pdf),x=>x.charCodeAt(0))],'Resume.pdf',{type:'application/pdf'})
 const transfer=new DataTransfer()
 transfer.items.add(file)
 resume.files=transfer.files
 resume.dispatchEvent(new Event('change',{bubbles:true}))
 await wait(1800)
 if(!matches()||!form.isConnected||form.action!==url)return pause('The listing changed. Verify the role.')
 if(!form.innerText.includes(file.name)&&resume.files[0]?.size!==file.size)return pause('Check the résumé upload.')
 if(entered.some(([el,v])=>!el.isConnected||el.value!==v))return pause('Verify contact details and screening answers.')
 for(const id of ['first_name','last_name','email']){
  if(!entered.some(([el])=>el.id===id))return pause('Complete your contact information.')
 }
 for(const el of form.querySelectorAll('input,textarea,select')){
  if(el.disabled||el.type==='hidden'||el===resume||entered.some(([field])=>el===field))continue
  if(el.id==='country'&&el.getAttribute('aria-required')==='false'&&!answers.phone)continue
  if(['cover_letter','cover_letter_text','resume_text'].includes(el.id)&&!el.required&&!el.value)continue
  if(el.name==='g-recaptcha-response')continue
  if(el.offsetWidth||el.required||el.getAttribute('aria-required')==='true')return pause('Complete the remaining questions or consent on the form.')
 }
 const button=form.querySelector('button[type=submit]')
 if(!button||button.innerText.trim().toLowerCase()!=='submit application'||button.disabled||button.getAttribute('aria-disabled')==='true'||!form.checkValidity()||form.querySelector('[aria-invalid=true],[aria-busy=true]')||/by (clicking|submitting)|i (agree|consent)|verify you are human/i.test(form.innerText))return pause('Review the employer’s requirements before submitting.')
 button.click()
 return {clicked:true}
}
function readOutcome(url){
 if(location.origin!=='https://job-boards.greenhouse.io'||!location.pathname.startsWith(new URL(url).pathname.split('/jobs/')[0]+'/'))return
 const text=document.body.innerText
 if(!document.querySelector('#application-form')&&/thank you for applying|application (?:was |has been )?(?:successfully )?(?:submitted|received)|we (?:have )?received your application/i.test(text))
  return {status:'Applied',reason:'Greenhouse displayed an application confirmation.'}
 if(document.querySelector('#application-form [aria-invalid=true]')||/verification code|verify you are human/i.test(text))
  return {status:'Needs input',reason:'Finish validation or verification in the application tab.'}
}
