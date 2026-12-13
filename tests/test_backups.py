import tempfile, unittest, sqlite3
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
import local_settings as ls
import server

class BackupTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.root=Path(self.tmp.name);self.data=self.root/'app'/'data';self.data.mkdir(parents=True)
  self.db=self.data/'bovimax.sqlite3';self.external=self.root/'external';self.external.mkdir()
  self.p=patch.multiple(ls,DATA=self.data,SETTINGS=self.data/'local_settings.json');self.p.start();self.addCleanup(self.p.stop)
  with closing(sqlite3.connect(self.db)) as c:server.migrate(c)
 def test_verified_snapshot_and_external_retention(self):
  ls.atomic_json(ls.SETTINGS,{'external_backup':str(self.external),'external_retention':2})
  names=[ls.snapshot(self.db) for _ in range(3)]
  folder=ls.external_dir(str(self.external));self.assertEqual(sorted(p.name for p in folder.glob('*.sqlite3')),names[1:]);self.assertTrue(ls.external_status()['ok'])
  for n in names[1:]:self.assertEqual(ls.digest(folder/n),ls.digest(self.data/'backups'/n))
  self.assertEqual(len(list((self.data/'backups').glob('*.sqlite3'))),3)
 def test_default_unlimited_and_unrelated_files(self):
  ls.atomic_json(ls.SETTINGS,{'external_backup':str(self.external)})
  names=[ls.snapshot(self.db) for _ in range(3)];folder=ls.external_dir(str(self.external));self.assertEqual(len(list(folder.glob('*.sqlite3'))),3)
  other=folder/'personal.sqlite3';other.write_bytes(b'keep')
  bad=folder/'bovimax-20000101-000000-000000.sqlite3';bad.write_bytes(b'broken')
  ls.atomic_json(ls.SETTINGS,{'external_backup':str(self.external),'external_retention':1});ls.snapshot(self.db)
  self.assertTrue(other.exists());self.assertTrue(bad.exists());self.assertEqual(len(list(folder.glob('bovimax-*.sqlite3'))),2)
 def test_corrupt_or_unrelated_database(self):
  bad=self.root/'bad.sqlite3';bad.write_bytes(b'invalid')
  with self.assertRaises(ValueError):ls.snapshot(bad)
  self.assertFalse(list((self.data/'backups').iterdir()))
  other=self.root/'other.sqlite3'
  with closing(sqlite3.connect(other)) as c:c.execute('create table example(x)');c.commit()
  with self.assertRaises(ValueError):ls.validate_backup(other)
 def test_invalid_foreign_key(self):
  with closing(sqlite3.connect(self.db)) as c:c.execute("insert into weights values('w','missing','2020-01-01','{}')");c.commit()
  with self.assertRaisesRegex(ValueError,'referências'):ls.snapshot(self.db)
 def test_failed_external_copy_does_not_prune(self):
  ls.atomic_json(ls.SETTINGS,{'external_backup':str(self.external),'external_retention':1});first=ls.snapshot(self.db)
  def corrupt(src,dst):Path(dst).write_bytes(b'broken')
  with patch.object(ls.shutil,'copy2',side_effect=corrupt):second=ls.snapshot(self.db)
  folder=ls.external_dir(str(self.external));self.assertTrue((folder/first).exists());self.assertFalse((folder/second).exists());self.assertFalse(ls.external_status()['ok']);self.assertTrue((self.data/'backups'/second).exists());self.assertFalse(list(folder.glob('*.partial')))
 def test_retention_validation(self):
  for v in (-1,1.5,True,10001,'abc'):
   with self.assertRaises(ValueError):ls.retention(v)
  self.assertEqual(ls.retention('0'),0);self.assertEqual(ls.retention(30),30)
