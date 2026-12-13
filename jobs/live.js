// Public employer data only. Preserve the scheduled snapshot when a board is unavailable.
async function refreshEmployerBoards(snapshot) {
  const boards = ['inmobi', 'zscaler', 'rubrik', 'databricks']
  const results = await Promise.allSettled(boards.map(async company => {
    const response = await fetch('https://boards-api.greenhouse.io/v1/boards/' + company + '/jobs', {
      credentials: 'omit', referrerPolicy: 'no-referrer', cache: 'no-store',
      signal: AbortSignal.timeout(8000)
    })
    if (!response.ok) throw Error('Board unavailable')
    const {jobs} = await response.json()
    const matches = jobs.filter(job =>
      /bengaluru|bangalore/i.test(job.location.name) &&
      /\b(senior|sr|lead|principal|staff|ii|iii|iv)\b/i.test(job.title) &&
      /data scien|applied scien|research scien|machine learning|deep learning|\b(ai|ml|nlp|genai|llm|ds)\b|computer vision|artificial intelligence|generative ai/i.test(job.title) &&
      !/\b(sales|recruiter|marketing|manager|crm|salesforce|technical solutions|solution architect)\b/i.test(job.title) &&
      job.absolute_url.startsWith('https://')
    )
    return [company, matches.map(job => ({
      company, title: job.title, location: job.location.name, url: job.absolute_url, date: job.updated_at.slice(0,10)
    }))]
  }))
  const live = new Map(results.filter(result => result.status === 'fulfilled').map(result => result.value))
  return {count: live.size, jobs: [...snapshot.filter(job => !live.has(job.company)), ...Array.from(live.values()).flat()]}
}
