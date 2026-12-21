"""Local SQLite safety tests. Uses only disposable temporary databases."""
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from storage import Store


class StoreSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'library.sqlite3'
        self.store = Store(self.source)
        self.addCleanup(self.store.close)

    def test_integrity_check_is_read_only(self):
        self.store.account = 'account-a'
        self.store.put('label', 'song', {'category': 'Slow'})
        self.assertTrue(self.store.integrity_check())
        self.assertEqual(self.store.get('label', 'song'), {'category': 'Slow'})

    def test_backup_includes_committed_wal_and_account_separation(self):
        self.store.account = 'account-a'
        self.store.put('label', 'one', {'category': 'Slow'})
        self.store.account = 'account-b'
        self.store.put('label', 'two', {'category': 'Hareketli'})
        destination = self.root / 'backup.sqlite3'
        self.assertEqual(self.store.backup_to(destination), destination)
        # A sqlite3 connection context commits/rolls back but does not close.
        # Windows keeps the file locked until close() is explicitly called.
        with closing(sqlite3.connect(destination)) as copy:
            self.assertEqual(copy.execute('PRAGMA integrity_check').fetchone(), ('ok',))
            rows = copy.execute('SELECT account,key FROM records ORDER BY account').fetchall()
        self.assertEqual(rows, [('account-a', 'one'), ('account-b', 'two')])

    def test_backup_never_overwrites_an_existing_file(self):
        destination = self.root / 'keep.sqlite3'
        destination.write_bytes(b'KEEP')
        with self.assertRaises(FileExistsError):
            self.store.backup_to(destination)
        self.assertEqual(destination.read_bytes(), b'KEEP')

    def test_same_source_and_missing_folder_rejected(self):
        with self.assertRaises(ValueError):
            self.store.backup_to(self.source)
        with self.assertRaises(FileNotFoundError):
            self.store.backup_to(self.root / 'missing' / 'backup.db')

    def test_backup_failure_cleans_own_partial_file(self):
        destination = self.root / 'failed.db'
        with patch.object(self.store, 'integrity_check', side_effect=sqlite3.DatabaseError('broken')):
            with self.assertRaises(sqlite3.DatabaseError):
                self.store.backup_to(destination)
        self.assertFalse(destination.exists())
        self.assertTrue(self.source.exists())


if __name__ == '__main__':
    unittest.main()
