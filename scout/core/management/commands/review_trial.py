from datetime import timedelta
from django.core.management.base import BaseCommand,CommandError
from core.transactions import identity_transaction
from django.utils.timezone import now
from core.models import Claim,Member
from core.urls import analyse,canonical,cipher,fingerprint

class Command(BaseCommand):
    help='List trial holds, or release a false positive after a manual identity check.'
    def add_arguments(self,parser):
        parser.add_argument('--release',type=int)
    @identity_transaction()
    def handle(self,*args,**opts):
        queue=Member.objects.filter(review=True,trial_start__isnull=True)
        if opts['release'] is None:
            for m in queue:self.stdout.write(f"Review member {m.pk}")
            return
        m=queue.filter(pk=opts['release']).first()
        if not m:raise CommandError('No eligible review found.')
        keys=analyse(cipher.decrypt(bytes(m.resume)))+[fingerprint('mail',canonical(m.email)),fingerprint('mobile',m.phone)]
        if m.linkedin:keys.append(fingerprint('linkedin',m.linkedin.rstrip('/').split('/')[-1].casefold()))
        for key in keys:Claim.objects.get_or_create(fingerprint=key,defaults={'owner':m})
        m.trial_start=now()
        m.trial_end=m.trial_start+timedelta(hours=48)
        m.review=False
        m.save()
        self.stdout.write('Approved one trial.')
