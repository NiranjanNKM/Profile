document.documentElement.dataset.scoutHelper='1'
document.addEventListener('click', async e=>{
 if(!e.isTrusted || e.target.disabled || e.target.id!=='runScout' || !e.target.closest('dialog[open]')) return
 const data=e.target.dataset
 if(!data.request || data.running) return
 data.running='true'
 const request=JSON.parse(data.request)
 const url=request.url
 let status='Check portal', reason='Connection lost. Confirm the result on the employer site.'
 try{
  const response=await chrome.runtime.sendMessage(request)
  if(response)({status,reason}=response)
 }catch{}
 document.dispatchEvent(new CustomEvent('scout-result',{detail:JSON.stringify({url,status,reason})}))
},true)
