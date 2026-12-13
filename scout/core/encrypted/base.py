"""SQLite backend with mandatory SQLCipher for member data, including sessions."""
import hashlib,hmac
from collections.abc import Mapping
from itertools import chain
from django.conf import settings
from django.db.backends.sqlite3 import base
from django.utils.asyncio import async_unsafe
from sqlcipher3 import dbapi2 as db

for name in ('BOOL','DATE','TIME','DATETIME','TIMESTAMP'):
    db.register_converter(name,base.Database.converters[name])
for kind,adapter in [(base.datetime.date,base.adapt_date),(base.datetime.datetime,base.adapt_datetime),(base.decimal.Decimal,str)]:
    db.register_adapter(kind,adapter)

class Cursor(db.Cursor):
    convert_query=base.SQLiteCursorWrapper.convert_query

    def query(self,sql,params):
        return self.convert_query(sql,param_names=list(params) if isinstance(params,Mapping) else None)

    def execute(self,sql,params=None):
        if params is None:
            return super().execute(sql)
        return super().execute(self.query(sql,params),params)

    def executemany(self,sql,rows):
        it=iter(rows)
        first=next(it,None)
        if first is None:return self
        return super().executemany(self.query(sql,first),chain([first],it))

class DatabaseWrapper(base.DatabaseWrapper):
    Database=db

    @async_unsafe
    def get_new_connection(self,conn_params):
        conn=db.connect(**conn_params)
        try:
            key=hmac.new(settings.SECRET_KEY.encode(),b'scout-db-v1',hashlib.sha256).hexdigest()
            conn.execute(f"""PRAGMA key = "x'{key}'" """)
            if not conn.execute('PRAGMA cipher_version').fetchone():
                raise RuntimeError('SQLCipher required')
            conn.execute('SELECT count(*) FROM sqlite_master').fetchone()
            conn.execute('PRAGMA temp_store=MEMORY')
            conn.execute('PRAGMA foreign_keys=ON')
            base.register_functions(conn)
            return conn
        except Exception:
            conn.close()
            raise

    def create_cursor(self,name=None):
        return self.connection.cursor(factory=Cursor)
