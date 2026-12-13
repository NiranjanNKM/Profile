import base64,hashlib,json,re,subprocess,sys
from datetime import timedelta
from urllib.parse import urlencode,urlparse
from cryptography.fernet import Fernet
from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from core.transactions import identity_transaction
from django.http import JsonResponse,FileResponse,HttpResponse,HttpResponseForbidden,Http404
from django.shortcuts import render,redirect
from django.urls import path
from django.utils.timezone import now
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from django.middleware.csrf import rotate_token
from .models import Member,Claim,Application
from .verify import issue,confirm,fingerprint

ROLES=['Senior Data Scientist','Lead Data Scientist','Principal Data Scientist','Senior AI Engineer','Lead AI Engineer','Principal AI Engineer','Machine Learning Engineer','Applied Scientist','Data Analyst','Software Engineer']
METHODS=[('direct','Employer website'),('linkedin','LinkedIn'),('naukri','Naukri'),('indeed','Indeed')]
STATES=['Saved','Applying','Applied','Interview','Offer','Rejected','Skipped']
cipher=Fernet(base64.urlsafe_b64encode(bytes.fromhex(fingerprint('key','resume-v1'))))
class Profile(forms.Form):
    name=forms.CharField(label='Full name',max_length=100)
    linkedin=forms.RegexField(r'(?i)^https://(?:www\.)?linkedin\.com/in/[\w-]{3,100}/?$',label='LinkedIn profile URL',max_length=150,required=False,widget=forms.URLInput(attrs={'placeholder':'https://www.linkedin.com/in/…'}))
    notice=forms.IntegerField(label='Notice period in days',min_value=0,max_value=365,help_text='Enter 0 if available immediately.')
    city=forms.RegexField(r"^[\w .'-]+$",label='Preferred city',max_length=80,widget=forms.TextInput(attrs={'list':'cities'}))
    roles=forms.MultipleChoiceField(label='Target roles',choices=[(r,r) for r in ROLES],widget=forms.CheckboxSelectMultiple)
    method=forms.ChoiceField(label='Preferred application route',choices=METHODS)
    resume=forms.FileField(label='Résumé PDF',required=False,widget=forms.FileInput(attrs={'accept':'application/pdf'}),help_text='Text-based PDF, up to 5 MB and 15 pages. A new upload replaces the previous version.')

def user(request):
    return Member.objects.filter(pk=request.session.get('member'),email_verified__isnull=False,phone_verified__isnull=False).first()

def active(m):
    return bool(m and not m.review and m.name and m.resume and any(t and t>now() for t in [m.trial_end,m.paid_until]))

def canonical(email):
    local,domain=email.casefold().split('@')
    if domain in ['gmail.com','googlemail.com']:
        return local.split('+')[0].replace('.','')+'@gmail.com'
    return email.casefold()

@never_cache
def login(request):
    if user(request):
        return redirect('/jobs/')
    if not settings.PROVIDERS_READY:
        return render(request,'offline.html',summary(),status=405 if request.method=='POST' else 200)
    session=request.session
    if session.get('verified_at',0) and now().timestamp()-session['verified_at']>1200:
        session.flush()
    step=session.get('step','email')
    error=''
    if request.method=='POST':
        post=request.POST
        if 'reset' in post:
            session.flush()
            return redirect('/')
        if 'resend' in post and step.endswith('_code'):
            channel=step.split('_')[0]
            error=issue(request,channel,session[channel])
        elif step=='email':
            email=post.get('email','').strip().casefold()
            try:
                validate_email(email)
                if email.count('@')!=1 or len(email)>254: raise ValidationError('email')
                error=issue(request,'email',email)
            except ValidationError:
                error='Enter a valid email address.'
        elif step=='phone':
            phone=re.sub(r'[ ()-]','',post.get('phone',''))
            if re.fullmatch(r'[6-9]\d{9}',phone):phone='+91'+phone
            if not re.fullmatch(r'\+91[6-9]\d{9}',phone):
                error='Enter a 10-digit Indian mobile number.'
            else:
                existing=Member.objects.filter(email=session['email']).first()
                if existing and existing.phone!=phone:
                    error='Use the mobile number already linked to this email.'
                else:
                    error=issue(request,'phone',phone)
        elif step.endswith('_code'):
            kind=step.split('_')[0]
            if not confirm(request,kind,post.get('code','').strip()):
                error='Code incorrect or expired. After five attempts, request another code.'
            elif kind=='email':
                session['verified_at']=now().timestamp()
                session['step']='phone'
            else:
                with identity_transaction():
                    email,phone=session['email'],session['phone']
                    m=Member.objects.filter(email=email).first()
                    if not m and not Member.objects.filter(phone=phone).exists():
                        m=Member.objects.create(email=email,phone=phone,email_verified=now(),phone_verified=now())
                    if not m or m.phone!=phone:
                        session.flush()
                        step='email'
                        error='These details are already linked to another account. Use the original email and mobile number.'
                    else:
                        session.flush()
                        session['member']=m.pk
                        rotate_token(request)
                        return redirect('/jobs/' if m.name else '/profile/')
        if not error:return redirect('/')
    return render(request,'login.html',{'step':step,'error':error,'destination':session.get(step.split('_')[0],''),'progress':['email','email_code','phone','phone_code'].index(step)+1})

@require_POST
def logout(request):
    request.session.flush()
    return redirect('/')

def analyse(data):
    if not data.startswith(b'%PDF-') or len(data)>5242880: raise ValueError()
    result=subprocess.run([sys.executable,'-I',str(settings.BASE/'core/pdf_text.py')],input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=8,env={})
    text=result.stdout.strip()
    if result.returncode or len(text)<100:raise ValueError()
    return [fingerprint('file',data),fingerprint('cv',text)]

@never_cache
def profile(request):
    m=user(request)
    if not m:return redirect('/')
    initial={k:getattr(m,k) for k in Profile.base_fields if k!='resume'}
    if not m.name:initial.update(city='Bengaluru',roles=['Senior Data Scientist'])
    form=Profile(request.POST or None,request.FILES or None,initial=initial)
    if request.method=='POST' and form.is_valid():
        fields=form.cleaned_data.copy()
        upload=fields.pop('resume')
        ids=[fingerprint('mail',canonical(m.email)),fingerprint('mobile',m.phone)]
        if fields['linkedin']:
            ids.append(fingerprint('linkedin',fields['linkedin'].rstrip('/').split('/')[-1].casefold()))
        if upload:
            try:
                data=upload.read(5242881)
                ids+=analyse(data)
                fields['resume']=cipher.encrypt(data)
            except (ValueError,subprocess.TimeoutExpired):
                form.add_error('resume','Use a readable, unencrypted PDF with at least 100 characters of résumé text.')
        elif not m.resume:form.add_error('resume','Please upload your résumé.')
        if form.is_valid():
            with identity_transaction():
                m=Member.objects.get(pk=m.pk)
                conflict=Claim.objects.filter(fingerprint__in=ids).exclude(owner=m).exists()
                if conflict and m.trial_start:
                    form.add_error(None,'Those details overlap another trial. Your saved profile was left unchanged.')
                else:
                    for k,v in fields.items():setattr(m,k,v)
                    if conflict or m.review:
                        m.review=True
                    else:
                        for key in ids:Claim.objects.get_or_create(fingerprint=key,defaults={'owner':m})
                        if m.trial_start is None:
                            m.trial_start=now()
                            m.trial_end=m.trial_start+timedelta(hours=48)
                    m.save()
                    return redirect('/jobs/')
    return render(request,'profile.html',{'form':form,'m':m})

@never_cache
def resume(request):
    m=user(request)
    if not m or not m.resume:raise Http404()
    response=HttpResponse(cipher.decrypt(bytes(m.resume)),content_type='application/pdf')
    response['Content-Disposition']='attachment; filename="resume.pdf"'
    return response

def searches(m):
    for role in m.roles:
        slug=lambda v:re.sub('[^a-z0-9]+','-',v.lower()).strip('-')
        city='Bangalore' if m.city.casefold()=='bengaluru' else m.city
        routes={
            'linkedin':'https://www.linkedin.com/jobs/search/?'+urlencode(dict(keywords=role,location=m.city+', India')),
            'naukri':'https://www.naukri.com/'+slug(role)+'-jobs-in-'+slug(city),
            'indeed':'https://in.indeed.com/jobs?'+urlencode(dict(q=role,l=m.city)),
            'direct':'https://www.google.com/search?'+urlencode({'q':role+' '+m.city+' (site:job-boards.greenhouse.io OR site:jobs.smartrecruiters.com OR site:myworkdayjobs.com)'})}
        yield role,routes[m.method]

def match(title,role):
    level=role.split()[0]
    if level in ['Lead','Principal','Senior'] and not re.search({'Lead':r'\blead\b','Principal':r'\bprincipal\b','Senior':r'\b(senior|sr)\b'}[level],title,re.I):
        return False
    family=role.split(' ',1)[1] if level in ['Lead','Principal','Senior'] else role
    pattern={'AI Engineer':r'(?=.*\b(ai|genai|artificial intelligence)\b)(?=.*engineer)','Machine Learning Engineer':r'(?=.*\b(ml|machine learning)\b)(?=.*engineer)'}.get(family,family)
    return bool(re.search(pattern,title,re.I))

def snapshot():
    feed=settings.FEED if settings.FEED.exists() else settings.BASE.parent/'jobs/jobs.json'
    return json.loads(feed.read_text())

def summary():
    data=snapshot()
    return dict(boards=data['sources']-len(data['failed']),count=len(data['jobs']),updated=data['time'])

@never_cache
def pulse(request):
    info=summary()
    if request.GET.get('member')=='1':
        m=user(request)
        if not active(m):return HttpResponseForbidden()
        last=Application.objects.filter(owner=m).order_by('-updated').values_list('updated',flat=True).first()
        info['revision']=fingerprint('revision',str([last,m.roles,m.city,m.method,m.name,m.notice,m.trial_end,m.pk]))
    return JsonResponse(info)

def jobs(m):
    if m.city.casefold() not in ('bengaluru','bangalore'):return {}
    items=snapshot()['jobs']
    return {j['url']:j for j in items if any(match(j['title'],r) for r in m.roles)}

@never_cache
def dashboard(request):
    m=user(request)
    if not m:return redirect('/')
    if not m.name:return redirect('/profile/')
    if not active(m):return render(request,'locked.html',{'m':m},status=403)
    history=Application.objects.filter(owner=m).order_by('-updated')
    seen=set(history.values_list('url',flat=True))
    return render(request,'dashboard.html',{'m':m,'roles':list(searches(m)),'provider':dict(METHODS)[m.method],
        'jobs':[j for u,j in jobs(m).items() if u not in seen],'history':history,'states':STATES})

@require_POST
def update(request):
    m=user(request)
    if not active(m):return HttpResponseForbidden()
    url=request.POST.get('url','').strip()
    state=request.POST.get('status','')
    if state not in STATES or len(url)>1000:return HttpResponseForbidden()
    j=jobs(m).get(url)
    existing=Application.objects.filter(owner=m,url=url).first()
    if existing:j={'title':existing.title,'company':existing.company}
    if not j:
        try:
            forms.URLField(max_length=1000).clean(url)
            if not url.startswith('https://') or not urlparse(url).hostname:raise ValidationError('url')
        except (ValueError,ValidationError):return HttpResponseForbidden()
        j={'title':request.POST.get('title','').strip()[:200],'company':urlparse(url).hostname[:140]}
        if not j['title']:return HttpResponseForbidden()
    Application.objects.update_or_create(owner=m,url=url,defaults={'company':j['company'],'title':j['title'],'status':state})
    if state=='Applying' and url in jobs(m):
        response=redirect(url)
        response['Referrer-Policy']='no-referrer'
        return response
    return redirect('/jobs/')

def asset(request,filename):
    if filename not in ['city.svg','main.css','pulse.js']:raise Http404()
    return FileResponse(open(settings.BASE/'assets'/filename,'rb'))

urlpatterns=[path('pulse/',pulse),path('',login),path('logout/',logout),path('profile/',profile),path('resume/',resume),path('jobs/',dashboard),path('update/',update),path('assets/<str:filename>',asset)]
