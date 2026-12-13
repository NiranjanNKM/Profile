importScripts('form.js')
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms))
const busy=new Set()
async function run(request){
 const {url}=request
 const tab=await chrome.tabs.create({url})
 for(let i=0;i<45;i++){
  await wait(500)
  const current=await chrome.tabs.get(tab.id)
  if(current.status!=='complete'||current.url==='about:blank')continue
  if(current.url!==url)return {status:'Needs input',reason:'The job redirected. Check the listing before continuing.'}
  await wait(900)
  const target={tabId:tab.id}
  let result
  try{
   const [entry]=await chrome.scripting.executeScript({target,func:fillApplication,args:[request]})
   result=entry.result
  }catch{}
  if(result?.reason)return {status:'Needs input',reason:result.reason}
  for(let n=0;n<22;n++){
   await wait(700)
   try{
    const [entry]=await chrome.scripting.executeScript({target,func:readOutcome,args:[url]})
    if(entry.result)return entry.result
   }catch{}
  }
  return {status:'Check portal',reason:'No confirmation detected. Check the form and your inbox before trying again.'}
 }
 return {status:'Needs input',reason:'The form took too long to open. Continue in the employer tab.'}
}
chrome.runtime.onMessage.addListener((request,sender,reply)=>{
 if(!['https://niranjannkm.github.io/Profile/jobs/','https://scout-members.onrender.com/jobs/'].some(prefix=>sender.url?.startsWith(prefix))||
    !/^https:\/\/job-boards\.greenhouse\.io\/[a-z0-9_-]+\/jobs\/\d+$/i.test(request.url)||busy.has(request.url))return
 busy.add(request.url)
 run(request).then(reply).catch(()=>reply({status:'Check portal',reason:'Tab closed or unavailable. Verify the outcome on the employer site.'})).finally(()=>busy.delete(request.url))
 return true
})
