"""Local, account-scoped storage. No OAuth credentials enter this database."""
import json
import os
import sqlite3
import threading
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('CREATE TABLE IF NOT EXISTS records (account TEXT, kind TEXT, key TEXT, value TEXT, updated TEXT, PRIMARY KEY(account,kind,key))')
        self.db.commit()
        self.account = 'offline'

    def put(self, kind, key, value):
        with self.lock, self.db:
            self.db.execute('INSERT OR REPLACE INTO records VALUES (?,?,?,?,?)',
                            (self.account, kind, str(key), json.dumps(value, ensure_ascii=False), datetime.now(timezone.utc).isoformat()))

    def get(self, kind, key, default=None):
        with self.lock:
            r = self.db.execute('SELECT value FROM records WHERE account=? AND kind=? AND key=?', (self.account,kind,str(key))).fetchone()
        return json.loads(r[0]) if r else default

    def list(self, kind):
        with self.lock:
            rows = self.db.execute('SELECT key,value,updated FROM records WHERE account=? AND kind=? ORDER BY updated DESC', (self.account,kind)).fetchall()
        return [(k,json.loads(v),d) for k,v,d in rows]

    def integrity_check(self):
        """Read-only SQLite integrity verification; raises on corruption."""
        with self.lock:
            result = self.db.execute('PRAGMA integrity_check').fetchall()
        if result != [('ok',)]:
            raise sqlite3.DatabaseError('Yerel veritabanı bütünlük kontrolü başarısız.')
        return True

    def backup_to(self, destination):
        """Explicit opt-in, transaction-consistent backup with WAL support."""
        destination = Path(destination).resolve()
        if destination == self.path.resolve():
            raise ValueError('Yedek hedefi kaynak veritabanıyla aynı olamaz.')
        if destination.exists():
            raise FileExistsError('Yedek hedefinde zaten bir dosya var.')
        if not destination.parent.is_dir():
            raise FileNotFoundError('Yedek hedef klasörü bulunamadı.')
        # Create exclusively to avoid a TOCTOU overwrite of user files.
        fd = os.open(str(destination), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        try:
            with self.lock:
                self.integrity_check()
                with closing(sqlite3.connect(str(destination))) as target:
                    self.db.backup(target)
                    check = target.execute('PRAGMA integrity_check').fetchall()
                    if check != [('ok',)]:
                        raise sqlite3.DatabaseError('Yedek bütünlük kontrolü başarısız.')
        except BaseException:
            destination.unlink(missing_ok=True)
            raise
        return destination

    def close(self):
        with self.lock:
            self.db.close()


def protect(data, decrypt=False):
    """Windows DPAPI, scoped to the current Windows user."""
    import ctypes
    from ctypes import wintypes
    class Blob(ctypes.Structure):
        _fields_ = [('size', wintypes.DWORD), ('data', ctypes.POINTER(ctypes.c_ubyte))]
    buffer = ctypes.create_string_buffer(data)
    source = Blob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_ubyte)))
    result = Blob()
    function = ctypes.windll.crypt32.CryptUnprotectData if decrypt else ctypes.windll.crypt32.CryptProtectData
    function.argtypes = [ctypes.POINTER(Blob),ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(Blob)]
    function.restype = wintypes.BOOL
    if not function(ctypes.byref(source),None,None,None,None,1,ctypes.byref(result)):
        raise OSError('Windows oturum koruması kullanılamadı.')
    try:
        return ctypes.string_at(result.data,result.size)
    finally:
        ctypes.windll.kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        ctypes.windll.kernel32.LocalFree(result.data)


class TokenVault:
    def __init__(self, path):
        self.path = Path(path)

    def save(self, value):
        import os
        if os.name != 'nt':
            return  # Memory-only sessions elsewhere; never fall back to plaintext.
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix('.tmp')
        temporary.write_bytes(protect(json.dumps(value).encode()))
        temporary.replace(self.path)

    def load(self):
        if not self.path.exists(): return {}
        try: return json.loads(protect(self.path.read_bytes(),True))
        except (OSError, ValueError, AttributeError): return {}

    def clear(self):
        self.path.unlink(missing_ok=True)
