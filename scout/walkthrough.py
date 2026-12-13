"""Export read-only design screens. No access to production member records."""
import os,re,shutil,secrets
from pathlib import Path
os.environ.update(DJANGO_SETTINGS_MODULE='core.settings',SCOUT_DB=':memory:',SCOUT_SECRET=secrets.token_hex(48))
import django
django.setup()
from django.template.loader import render_to_string
from core.urls import Profile,searches,jobs,STATES
from core.models import Member
root=Path(__file__).resolve().parent
out=root.parent/'membership'
out.mkdir(exist_ok=True)
shutil.copytree(root/'assets',out/'assets',dirs_exist_ok=True)
m=Member(name='Asha',email='asha@example.org',phone='+91 ••••• •••••',notice=30,city='Bengaluru',roles=['Senior AI Engineer','Applied Scientist'],method='linkedin')
screens=[('index','Email','login',dict(step='email',progress=1)),('code','Code','login',dict(step='email_code',progress=2,destination=m.email)),('phone','Mobile','login',dict(step='phone',progress=3)),('sms','SMS','login',dict(step='phone_code',progress=4,destination=m.phone)),('profile','Preferences','profile',dict(m=m,form=Profile(initial={k:getattr(m,k) for k in Profile.base_fields if k!='resume'}))),('jobs','Jobs','dashboard',dict(m=m,provider='LinkedIn',roles=list(searches(m)),jobs=list(jobs(m).values())[:4],states=STATES,history=[])),('locked','Trial end','locked',dict(m=m))]
for idx,(slug,label,tpl,ctx) in enumerate(screens):
    html=render_to_string(tpl+'.html',ctx)
    html=html.replace('/assets/','assets/').replace('Free trial until  IST','48 hours of trial access').replace('ended  IST','has ended')
    html=re.sub(r'<form\b[^>]*>','<div>',html).replace('</form>','</div>')
    html=re.sub(r'<(input|select|button)\b',r'<\1 disabled',html)
    html=re.sub(r'href="/(jobs|profile)/"',r'href="\1.html"',html).replace('href="/"','href="index.html"')
    html=html.replace('<head>',"""<head><meta name="robots" content="noindex"><meta http-equiv="Content-Security-Policy" content="default-src 'self'; style-src 'self' 'unsafe-inline'; form-action 'none'"><style>.strip{padding:14px 4%;background:#103e3a;color:white;text-align:center;font-size:14px}.strip a{display:inline-block;padding:5px 10px;color:white}.strip a.selected{color:#103e3a;border-radius:7px;background:#c7f699}button:disabled{cursor:default;opacity:.7}</style>""")
    links=' '.join(f'<a class="{"selected" if s==slug else ""}" href="{s}.html">{i+1} {name}</a>' for i,(s,name,_,_) in enumerate(screens))
    html=html.replace('<body>','<body><div class="strip"><strong>Read-only preview</strong> · Select a screen below. Sign-in and uploads are disabled.<br>'+links+'</div>')
    (out/(slug+'.html')).write_text(html)
