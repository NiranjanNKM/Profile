"""Public dashboard assets only, for installations awaiting a member database."""
import mimetypes
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / 'jobs'
FILES = {'index.html', 'app.js', 'decisions.js', 'live.js', 'style.css',
         'city.svg', 'jobs.json', 'scout-helper.zip'}

def application(environ, start_response):
    if environ['REQUEST_METHOD'] not in {'GET', 'HEAD'}:
        start_response('405 Method Not Allowed', [('Allow', 'GET, HEAD')])
        return []
    path = environ['PATH_INFO']
    if path in {'/', '/login', '/login/'}:
        start_response('302 Found', [('Location', 'https://niranjannkm.github.io/Profile/membership/'),
                                     ('Cache-Control', 'no-store')])
        return []
    if path == '/jobs':
        start_response('302 Found', [('Location', '/jobs/')])
        return []
    filename = path.removeprefix('/jobs/') or 'index.html'
    if not path.startswith('/jobs/') or filename not in FILES:
        start_response('404 Not Found', [])
        return []
    data = (ROOT / filename).read_bytes()
    mime = mimetypes.guess_type(filename)[0] or 'application/octet-stream'
    start_response('200 OK', [('Content-Type', mime), ('Content-Length', str(len(data))),
                              ('X-Content-Type-Options', 'nosniff')])
    return [] if environ['REQUEST_METHOD'] == 'HEAD' else [data]
