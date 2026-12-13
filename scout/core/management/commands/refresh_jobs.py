import json,os,runpy,time
from pathlib import Path
from django.core.management.base import BaseCommand,CommandError
from django.conf import settings

class Command(BaseCommand):
    help='Update a public listings snapshot atomically. Use a path outside the source tree.'
    def add_arguments(self,parser):
        parser.add_argument('--watch',action='store_true')
    def handle(self,*args,**opts):
        if not os.getenv('SCOUT_FEED'):
            raise CommandError('Set SCOUT_FEED to a writable runtime file.')
        source=Path(settings.BASE).parent/'jobs/scan.py'
        collector=runpy.run_path(str(source))
        while True:
            try:
                snapshot=collector['collect']()
                destination=settings.FEED
                temp=destination.with_suffix('.tmp')
                temp.write_text(json.dumps(snapshot))
                temp.replace(destination)
                self.stdout.write('Snapshot updated')
            except Exception as e:
                self.stderr.write('Refresh failed, retaining previous results: '+type(e).__name__)
                if not opts['watch']:raise
            if not opts['watch']:break
            time.sleep(300)
