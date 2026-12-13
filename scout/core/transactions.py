from contextlib import contextmanager
from django.db import connection, transaction


@contextmanager
def identity_transaction():
    """Serialize trial claims, OTP attempts and verified contact pairing."""
    with transaction.atomic():
        if connection.vendor == 'postgresql':
            with connection.cursor() as cursor:
                cursor.execute('SELECT pg_advisory_xact_lock(15430528)')
        yield
