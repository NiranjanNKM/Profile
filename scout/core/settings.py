import os
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
SECRET_KEY=os.environ['SCOUT_SECRET']
if len(SECRET_KEY)<48:
    raise RuntimeError('Use a stable random SCOUT_SECRET of at least 48 characters.')
ALLOWED_HOSTS=[os.getenv('SCOUT_HOST') or os.getenv('RENDER_EXTERNAL_HOSTNAME') or 'localhost','127.0.0.1']
ROOT_URLCONF='core.urls'
INSTALLED_APPS=['django.contrib.sessions','core']
DEFAULT_AUTO_FIELD='django.db.models.BigAutoField'
if os.getenv('DATABASE_URL'):
    import dj_database_url
    database = dj_database_url.config()
    if database['ENGINE'] != 'django.db.backends.postgresql':
        raise ValueError('DATABASE_URL must be PostgreSQL')
    if database['HOST'] not in ('localhost', '127.0.0.1'):
        database.setdefault('OPTIONS', {})['sslmode'] = 'verify-full'
        database['OPTIONS']['sslrootcert'] = 'system'
    DATABASES = {'default': database}
else:
    DATABASES={'default':{'ENGINE':'core.encrypted','NAME':os.environ['SCOUT_DB'],
                          'OPTIONS':{'transaction_mode':'IMMEDIATE','timeout':12}}}
MIDDLEWARE=['django.middleware.security.SecurityMiddleware','django.contrib.sessions.middleware.SessionMiddleware',
            'django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware',
            'django.middleware.clickjacking.XFrameOptionsMiddleware']
TEMPLATES=[{'BACKEND':'django.template.backends.django.DjangoTemplates','APP_DIRS':True}]
USE_TZ=True
TIME_ZONE='Asia/Kolkata'
SESSION_COOKIE_AGE=12*3600
SESSION_COOKIE_SAMESITE='Lax'
SESSION_COOKIE_SECURE=CSRF_COOKIE_SECURE=SECURE_SSL_REDIRECT=os.getenv('LOCAL_HTTP')!='1'
if os.getenv('TRUST_PROXY')=='1':
    SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO','https')
SECURE_HSTS_SECONDS=31536000 if SECURE_SSL_REDIRECT else 0
SECURE_REFERRER_POLICY='same-origin'
EMAIL_HOST=os.getenv('SMTP_HOST','')
EMAIL_PORT=int(os.getenv('SMTP_PORT','587'))
EMAIL_HOST_USER=os.getenv('SMTP_USER','')
EMAIL_HOST_PASSWORD=os.getenv('SMTP_PASSWORD','')
EMAIL_USE_TLS=True
EMAIL_TIMEOUT=10
DEFAULT_FROM_EMAIL=os.getenv('SMTP_FROM','')
FILE_UPLOAD_MAX_MEMORY_SIZE=6*1024*1024
DATA_UPLOAD_MAX_NUMBER_FILES=1
MIDDLEWARE.insert(0,'core.privacy.protect')
FILE_UPLOAD_HANDLERS=['django.core.files.uploadhandler.MemoryFileUploadHandler']
RESEND_API_KEY=os.getenv('RESEND_API_KEY','')
PROVIDERS_READY=bool((EMAIL_HOST or RESEND_API_KEY) and DEFAULT_FROM_EMAIL and all(os.getenv(k) for k in ('TWILIO_SID','TWILIO_TOKEN','TWILIO_FROM')))
FEED=Path(os.getenv('SCOUT_FEED',BASE.parent/'jobs/jobs.json'))
