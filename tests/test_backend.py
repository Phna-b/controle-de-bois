import copy,json,os,sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
TEMP=tempfile.TemporaryDirectory()
os.environ['BOVIMAX_DATA']=TEMP.name
import server

class BackendTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
  root=Path(self.tmp.name)
  self.patch=patch.multiple(server,DB=root/'db.sqlite3',backup=lambda: 'test-backup',settings=lambda:{'external_backup':''});self.patch.start();self.addCleanup(self.patch.stop)
  server.init()
 def animal(self):
  return {'id':'a1','ferro':'001','status':'Vivo','entry':'2020-01-01','statusHistory':[{'from':'','to':'Vivo','date':'2020-01-01','reason':'Cadastro'}]}
 def test_migration_idempotent(self):
  d,r=server.state();d['animals'].append(self.animal());server.write(d,r)
  with server.connect() as c: c.execute('DROP TABLE audit_events');c.execute('PRAGMA user_version=0')
  original=server.state();server.init();server.init();self.assertEqual(original,server.state())
  with server.connect() as c:
   self.assertEqual(c.execute('PRAGMA user_version').fetchone()[0],2);self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
 def test_newer_schema(self):
  with server.connect() as c:c.execute('PRAGMA user_version=999')
  with self.assertRaises(ValueError):server.init()
 def test_audit_crud_and_rejection(self):
  d,r=server.state();d['animals'].append(self.animal());r=server.write(d,r)
  d,_=server.state();d['weights'].append({'id':'w1','ferro':'001','date':'2020-02-01','weight':200});r=server.write(d,r)
  d,_=server.state();d['weights'][0]['weight']=250;r=server.write(d,r)
  d,_=server.state();d['weights']=[];r=server.write(d,r)
  d,_=server.state();d['animals']=[];r=server.write(d,r)
  rows=server.audit_page(entity='weights')['rows'];self.assertEqual([x['operation'] for x in rows],['Exclusão','Alteração','Inclusão']);self.assertEqual(json.loads(rows[1]['before_json'])['weight'],200);self.assertEqual(json.loads(rows[1]['after_json'])['weight'],250)
  self.assertEqual(server.audit_page(entity='animals')['rows'][0]['operation'],'Exclusão')
  count=server.audit_page()['total'];d,_=server.state();d['animals']=[self.animal(),dict(self.animal(),id='a2')]
  with self.assertRaises(ValueError):server.write(d,r)
  self.assertEqual(server.audit_page()['total'],count);self.assertEqual(server.state()[1],r)
 def test_import_and_config(self):
  d,r=server.state();d['config']['days']=60;d['animals']=[self.animal()];r=server.write(d,r,True)
  self.assertEqual(server.audit_page(entity='config')['rows'][0]['source'],'Importação')
  d,_=server.state();d['animals']=[];server.write(d,r,True,'Restauração SQLite');self.assertEqual(server.audit_page(entity='animals')['rows'][0]['source'],'Restauração SQLite')
 def test_rollback_atomic(self):
  d,r=server.state();d['animals']=[self.animal()]
  with server.connect() as c:c.execute("CREATE TRIGGER fail_insert BEFORE INSERT ON animals BEGIN SELECT RAISE(ABORT,'failure'); END")
  with self.assertRaises(sqlite3.IntegrityError):server.write(d,r)
  self.assertEqual(server.audit_page()['total'],0);self.assertEqual(server.state()[1],r)
 def test_duplicate_write_atomic(self):
  d,r=server.state();d['animals']=[self.animal()];r=server.write(d,r)
  d,_=server.state();d['weights']=[{'id':'w1','ferro':'001','date':'2020-02-01','weight':200}];r=server.write(d,r)
  before=server.state(); audit=server.audit_page()['total']; d=copy.deepcopy(before[0]);d['weights'].append(dict(d['weights'][0],id='w2',weight='200.0'))
  for importing in (False,True):
   with self.assertRaisesRegex(ValueError,'duplicada'):server.write(copy.deepcopy(d),r,importing)
   self.assertEqual(server.state(),before);self.assertEqual(server.audit_page()['total'],audit)
 def test_revision_conflict(self):
  d,r=server.state();server.write(d,r)
  with self.assertRaises(ValueError):server.write(d,r)

if __name__=='__main__':unittest.main()
