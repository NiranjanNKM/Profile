"""Collect public listings. No applicant data is read or stored."""
import concurrent.futures, json, re, datetime, urllib.request, pathlib, html
boards = "stripe databricks groww rubrik cloudflare cockroachlabs okta zscaler elastic twilio airbnb mongodb toast datadog netskope newrelic inmobi jumio thetradedesk dunnhumby".split()
smart = "Visa BoschGroup WesternDigital PublicisGroupe NielsenIQ Experian ServiceNow PaloAltoNetworks Freshworks HARMANInternational".split()
def matches(title,city):
    return (re.search(r'Bengaluru|Bangalore',city,re.I) and
        re.search(r'\b(senior|sr|lead|principal|staff|ii|iii|iv)\b',title,re.I) and
        re.search(r'data scien|applied scien|research scien|machine learning|deep learning|\b(ai|ml|nlp|genai|llm|ds)\b|computer vision|artificial intelligence|generative ai',title,re.I)
        and not re.search(r'\b(sales|recruiter|marketing|account executive|manager|crm|salesforce|technical solutions|solution architect|web,)\b',title,re.I))
def fetch(url):
    with urllib.request.urlopen(url,timeout=18) as r: return json.load(r)
def scan(board):
    rows=[]
    try:
        if board in smart:
            url=f'https://api.smartrecruiters.com/v1/companies/{board}/postings?country=in&limit=100'
            data=fetch(url)
            for offset in range(0,min(500,data['totalFound']),100):
                if offset: data=fetch(url+f'&offset={offset}')
                for j in data['content']:
                    rows.append((j['name'],j['location'].get('city') or '',f"https://jobs.smartrecruiters.com/{board}/{j['id']}",j['releasedDate']))
        else:
            for j in fetch(f'https://boards-api.greenhouse.io/v1/boards/{board}/jobs')['jobs']:
                rows.append((j['title'],j['location']['name'],j['absolute_url'],j['updated_at']))
        return [dict(company=board,title=html.unescape(t),url=u,date=d[:10],location=c) for t,c,u,d in rows if matches(t,c) and u.startswith('https://')]
    except Exception as e:
        print(board,str(e)[:80],flush=True)
        return None
def collect():
    names=boards+smart
    with concurrent.futures.ThreadPoolExecutor(10) as pool:
        results=dict(zip(names,pool.map(scan,names)))
    jobs={j['url']:j for group in results.values() if group for j in group}
    failed=[k for k,v in results.items() if v is None]
    print(len(jobs),set(names)-set(failed),flush=True)
    if len(failed)>len(names)*.6 or not jobs: raise RuntimeError('Incomplete scan, preserving previous results')
    return dict(time=datetime.datetime.now(datetime.timezone.utc).isoformat(),sources=len(names),failed=failed,jobs=sorted(jobs.values(),key=lambda j:j['date'],reverse=True))

if __name__=='__main__':
    pathlib.Path(__file__).with_name('jobs.json').write_text(json.dumps(collect(),indent=2)+'\n')
