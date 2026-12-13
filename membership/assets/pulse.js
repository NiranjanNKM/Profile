const sync = document.getElementById('sync')
if (sync) {
  const member = sync.dataset.member === '1'
  let previous = '', dirty = false
  document.addEventListener('input',()=>{ dirty = true })
  async function poll(){
    try {
      const response = await fetch('/pulse/' + (member?'?member=1':''), {cache:'no-store'})
      if(member && response.status===403){location.replace('/jobs/');return}
      if(!response.ok)throw Error()
      const info = await response.json()
      const revision = info.updated + info.revision
      if(member && previous && previous !== revision){
        if(!dirty){location.reload();return}
        sync.textContent='Updates available. Save your edits and refresh.'
        return
      }
      previous=revision
      if(!member){
        for(const key of ['boards','count'])document.getElementById(key).textContent=info[key]
        document.getElementById('updated').textContent=new Date(info.updated).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})+' IST'
      }
      sync.textContent=(Date.now()-Date.parse(info.updated)>900000?'Scan delayed':'Feed connected')+' · Checked '+new Date().toLocaleTimeString()
    } catch {sync.textContent='Connection interrupted. Retrying…'}
    finally {setTimeout(poll,10000)}
  }
  poll()
}
