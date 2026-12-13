import json
import base64, hashlib, hmac, os, secrets, urllib.request, urllib.parse
from datetime import timedelta
from django.conf import settings
from django.core.mail import send_mail
from core.transactions import identity_transaction
from django.utils.timezone import now
from .models import Challenge,Limit

def fingerprint(kind,value):
    data=value if isinstance(value,bytes) else value.encode()
    return hmac.new(settings.SECRET_KEY.encode(),kind.encode()+b':'+data,hashlib.sha256).hexdigest()

def deliver(kind,target,code):
    message=f'Your Scout verification code is {code}. It expires in 10 minutes. Do not share this code.'
    if kind=='email':
        if settings.RESEND_API_KEY:
            payload = {'from': settings.DEFAULT_FROM_EMAIL, 'to': [target],
                       'subject': 'Verify your Scout account', 'text': message}
            req = urllib.request.Request('https://api.resend.com/emails',
                data=json.dumps(payload).encode(),
                headers={'Content-Type': 'application/json', 'User-Agent': 'Scout/1.0',
                         'Authorization': 'Bearer ' + settings.RESEND_API_KEY})
            with urllib.request.urlopen(req, timeout=10) as reply:
                if not json.load(reply).get('id'):
                    raise RuntimeError('Email delivery request was not accepted')
            return
        if not settings.EMAIL_HOST or not settings.DEFAULT_FROM_EMAIL:
            raise RuntimeError()
        if send_mail('Verify your Scout account',message,settings.DEFAULT_FROM_EMAIL,[target])!=1:
            raise RuntimeError()
    else:
        sid=os.environ['TWILIO_SID']
        auth=base64.b64encode((sid+':'+os.environ['TWILIO_TOKEN']).encode()).decode()
        data=urllib.parse.urlencode({'To':target,'From':os.environ['TWILIO_FROM'],'Body':message}).encode()
        req=urllib.request.Request('https://api.twilio.com/2010-04-01/Accounts/'+sid+'/Messages.json',data,
                                   headers={'Authorization':'Basic '+auth})
        with urllib.request.urlopen(req,timeout=10) as reply:
            if reply.status!=201:
                raise RuntimeError()

def issue(request,kind,target):
    stamp=now()
    address=fingerprint(kind,target)
    nonce=secrets.token_hex(24)
    code=f'{secrets.randbelow(1000000):06d}'
    with identity_transaction():
        Limit.objects.filter(expires__lte=stamp).delete()
        Challenge.objects.filter(created__lte=stamp-timedelta(minutes=10)).delete()
        if Challenge.objects.filter(address=address,created__gt=stamp-timedelta(seconds=60)).exists():
            return 'Wait one minute before requesting another code.'
        # Only rely on forwarded addresses when the hosting proxy is configured to overwrite them.
        ip=request.META.get('REMOTE_ADDR','')
        if os.getenv('TRUST_PROXY')=='1':
            ip=request.META.get('HTTP_X_FORWARDED_FOR',ip).split(',')[-1].strip()
        for subject,cap in [(address,5),('ip:'+ip,25),('all:'+kind,250)]:
            counter,_=Limit.objects.get_or_create(key=fingerprint('limit',subject),defaults={'expires':stamp+timedelta(hours=1)})
            if counter.count>=cap:
                return 'Too many requests. Try again in an hour.'
            counter.count+=1
            counter.save()
        Challenge.objects.update_or_create(address=address,defaults=dict(digest=fingerprint(nonce,code),created=stamp,attempts=0))
    try:
        deliver(kind,target,code)
    except Exception:
        Challenge.objects.filter(address=address,created=stamp).delete()
        return 'We could not send a code. Please try again later.'
    request.session['nonce']=nonce
    request.session['step']=kind+'_code'
    request.session[kind]=target

@identity_transaction()
def confirm(request,kind,code):
    address=fingerprint(kind,request.session[kind])
    record=Challenge.objects.filter(address=address).first()
    if not record or record.attempts>=5 or (now()-record.created).total_seconds()>600:
        return False
    record.attempts+=1
    record.save()
    if not hmac.compare_digest(record.digest,fingerprint(request.session['nonce'],code)):
        return False
    record.delete()
    request.session.pop('nonce')
    return True
