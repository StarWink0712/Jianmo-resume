from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from backend.store import Store
from backend.backup import import_backup
from core.contracts import ROOT, build_case, cases, json_bytes


class StorageUpgradeTests(unittest.TestCase):
    def test_old_avatar_database_migrates_and_survives_restart(self):
        document, assets = build_case(next(case for case in cases() if case['id'] == 'avatar'))
        document['attachments'][0]['sha256'] = 'old-storage-key'
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'resumes.sqlite3'
            with closing(sqlite3.connect(path)) as db, db:
                db.executescript('''
                    CREATE TABLE resumes(id TEXT PRIMARY KEY, revision INTEGER NOT NULL);
                    CREATE TABLE revisions(resume_id TEXT, revision INTEGER, document TEXT,
                                           PRIMARY KEY(resume_id,revision));
                    CREATE TABLE blobs(sha256 TEXT PRIMARY KEY, content BLOB NOT NULL);
                    PRAGMA user_version=1;
                ''')
                db.execute('INSERT INTO resumes VALUES(?,?)', (document['id'], document['revision']))
                db.execute('INSERT INTO revisions VALUES(?,?,?)',
                           (document['id'], document['revision'], json_bytes(document).decode()))
                db.execute('INSERT INTO blobs VALUES(?,?)', ('old-storage-key', next(iter(assets.values()))))
            for _ in range(2):
                store = Store(path)
                try:
                    self.assertEqual(store.get(document['id']), document)
                    self.assertEqual(store.assets(document), assets)
                    self.assertEqual(store.db.execute('PRAGMA user_version').fetchone()[0], 2)
                    self.assertIsNone(store.db.execute("SELECT 1 FROM sqlite_master WHERE name='blobs'").fetchone())
                finally:
                    store.close()

    def test_existing_bundled_backups_remain_importable(self):
        for path in (ROOT / 'examples/backups').glob('*.resume.zip'):
            with self.subTest(path=path.name):
                document, assets = import_backup(path.read_bytes())
                self.assertTrue(document['title'])
                self.assertEqual(len(assets), len(document['attachments']))


if __name__ == '__main__':
    unittest.main()
