import re
from datetime import timedelta
from unittest.mock import patch
from django.test import TestCase,Client,override_settings
from django.utils.timezone import now
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import Member,Application,Challenge
from .urls import analyse

def pdf(line):
    stream=('BT /F1 10 Tf 12 720 Td ('+line*12+') Tj ET').encode()
    objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Count 1 /Kids [3 0 R] >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
        b'<< /Length %d >>\nstream\n'%len(stream)+stream+b'\nendstream']
    out=b'%PDF-1.4\n'
    offsets=[]
    for i,o in enumerate(objects,1):
        offsets.append(len(out))
        out+=b'%d 0 obj\n'%i+o+b'\nendobj\n'
    pos=len(out)
    out+=b'xref\n0 6\n0000000000 65535 f \n'
    for off in offsets:out+=b'%010d 00000 n \n'%off
    return out+b'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF'%pos

@override_settings(SECURE_SSL_REDIRECT=False,PROVIDERS_READY=True)
class Flow(TestCase):
    def setUp(self):
        self.sms=patch('core.verify.deliver').start()
        self.addCleanup(patch.stopall)

    def checkin(self,n=1):
        self.client=Client()
        self.client.post('/',{'email':f'person{n}@example.org'})
        self.client.post('/',{'code':self.sms.call_args.args[2]})
        self.assertEqual(self.client.get('/jobs/').status_code,302)
        self.client.post('/',{'phone':f'988888888{n}'})
        self.assertEqual(self.client.get('/profile/').status_code,302)
        self.client.post('/',{'code':self.sms.call_args.args[2]})
        self.assertEqual(self.client.get('/profile/').status_code,200)

    def enroll(self,line='AI engineering experience in retail. ',linkedin=''):
        return self.client.post('/profile/',{'name':'Test User','city':'Bengaluru','roles':['Senior AI Engineer'],
            'notice':30,'method':'linkedin','linkedin':linkedin,'resume':SimpleUploadedFile('file.pdf',pdf(line))})

    def test_flow(self):
        self.assertContains(self.client.get('/'),'Send email code')
        self.checkin()
        self.assertRedirects(self.enroll(),'/jobs/')
        member=Member.objects.get()
        self.assertEqual(member.trial_end-member.trial_start,timedelta(hours=48))
        self.assertNotIn(b'%PDF',member.resume)
        self.assertTrue(self.client.get('/resume/').content.startswith(b'%PDF'))
        self.assertContains(self.client.get('/jobs/'),'linkedin.com/jobs/search')
        self.client.post('/update/',{'url':'https://example.org/job','title':'Engineer','status':'Saved'})
        self.assertEqual(Application.objects.get().owner,member)
        self.assertEqual(self.enroll('Different CV skills in AI. ').status_code,302)
        self.assertEqual(Member.objects.get().trial_end,member.trial_end)
        Member.objects.update(trial_end=now()-timedelta(seconds=1))
        self.assertEqual(self.client.get('/jobs/').status_code,403)
        self.assertEqual(self.client.post('/update/',{}).status_code,403)
        self.client.post('/logout/')
        self.assertEqual(self.client.get('/resume/').status_code,404)
        self.checkin()
        self.assertEqual(self.client.get('/jobs/').status_code,403)

    def test_new_contacts_same_cv(self):
        self.checkin()
        self.enroll()
        self.checkin(2)
        self.enroll()
        self.assertTrue(Member.objects.last().review)
        self.assertIsNone(Member.objects.last().trial_start)
        self.assertEqual(self.client.get('/jobs/').status_code,403)
        self.enroll('Totally new resume data. ')
        self.assertEqual(self.client.get('/jobs/').status_code,403)

    def test_linkedin(self):
        self.checkin()
        self.enroll(linkedin='https://www.linkedin.com/in/example/')
        self.checkin(2)
        self.enroll('Other skills in human resources. ','https://linkedin.com/in/EXAMPLE')
        self.assertTrue(Member.objects.last().review)

    def test_invalid(self):
        self.client.post('/',{'email':'test@example.org'})
        code=self.sms.call_args.args[2]
        for i in range(5):self.client.post('/',{'code':'invalid'})
        self.client.post('/',{'code':code})
        self.assertEqual(self.client.session['step'],'email_code')
        self.assertEqual(Challenge.objects.get().attempts,5)
        self.assertFalse(Member.objects.exists())
        self.assertEqual(self.client.get('/resume/').status_code,404)
        with self.assertRaises(ValueError):analyse(b'%PDF-broken')

    def test_no_provider(self):
        self.sms.side_effect=RuntimeError()
        self.assertContains(self.client.post('/',{'email':'test@example.org'}),'could not send')
        self.assertFalse(Challenge.objects.exists())

    def test_normalized(self):
        self.assertEqual(analyse(pdf('My experience as a developer. first@example.org '))[1],
                         analyse(pdf('My experience as a developer. second@example.org '))[1])

    def test_isolation(self):
        self.checkin()
        self.enroll()
        self.client.post('/update/',{'url':'https://example.org/job','title':'Private job','status':'Saved'})
        first=self.client.get('/resume/').content
        self.checkin(2)
        self.enroll('Unrelated resume with other skills. ')
        self.assertNotEqual(first,self.client.get('/resume/?id=1').content)
        self.assertNotContains(self.client.get('/jobs/'),'Private job')

    def test_manual_review(self):
        from django.core.management import call_command
        from django.core.management.base import CommandError
        self.checkin()
        self.enroll()
        self.checkin(2)
        self.enroll()
        pk=Member.objects.last().pk
        call_command('review_trial',release=pk)
        self.assertEqual(self.client.get('/jobs/').status_code,200)
        with self.assertRaises(CommandError):call_command('review_trial',release=pk)

    def test_shared_phone(self):
        self.checkin()
        self.client=Client()
        self.client.post('/',{'email':'other@example.org'})
        self.client.post('/',{'code':self.sms.call_args.args[2]})
        self.client.post('/',{'phone':'+91 9888888881'})
        self.assertContains(self.client.post('/',{'code':self.sms.call_args.args[2]}),'already linked')
        self.assertEqual(Member.objects.count(),1)

    @override_settings(PROVIDERS_READY=False)
    def test_locked_without_providers(self):
        self.assertContains(self.client.get('/'),'Registration paused')
        self.assertEqual(self.client.post('/',{'email':'test@example.org'}).status_code,405)
        self.assertFalse(Challenge.objects.exists())
        self.sms.assert_not_called()

    def test_feed_access(self):
        public=self.client.get('/pulse/')
        self.assertEqual(set(public.json()),{'count','boards','updated'})
        self.assertIn('no-store',public['Cache-Control'])
        self.assertEqual(self.client.get('/pulse/?member=1').status_code,403)
        self.checkin()
        self.enroll()
        revision=self.client.get('/pulse/?member=1').json()['revision']
        self.client.post('/update/',{'url':'https://example.org/job','title':'Engineer','status':'Saved'})
        self.assertNotEqual(revision,self.client.get('/pulse/?member=1').json()['revision'])

    def test_storage_encryption(self):
        import tempfile,sqlite3
        from pathlib import Path
        from django.db import connection
        if connection.vendor != 'sqlite':
            self.skipTest('SQLCipher file format test')
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'encrypted.db'
            params=connection.get_connection_params()
            params['database']=str(target)
            db=connection.get_new_connection(params)
            db.execute('CREATE TABLE marker (contact TEXT)')
            db.execute('INSERT INTO marker VALUES (?)',('test-person@example.org',))
            db.commit()
            db.close()
            self.assertNotIn(b'test-person@example.org',target.read_bytes())
            self.assertFalse(target.read_bytes().startswith(b'SQLite format'))
            plain=sqlite3.connect(target)
            with self.assertRaises(sqlite3.DatabaseError):
                plain.execute('SELECT * FROM marker')
            plain.close()
            reopened=connection.get_new_connection(params)
            self.assertEqual(reopened.execute('SELECT contact FROM marker').fetchone()[0],'test-person@example.org')
            reopened.close()
