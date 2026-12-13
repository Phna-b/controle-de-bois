"""Settings and independent SQLite snapshots, shared by server and launcher."""
import os, json, sqlite3, tempfile, shutil, re, hashlib
from contextlib import closing
from pathlib import Path
from datetime import datetime
DATA=Path(os.environ.get('BOVIMAX_DATA',str(Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'BoviMax'/'data')))
SETTINGS=DATA/'local_settings.json'
def settings():
 try: d=json.loads(SETTINGS.read_text(encoding='utf-8'))
 except (OSError,ValueError): d={}
 return {'auto_update':d.get('auto_update') is True,'external_backup':str(d.get('external_backup') or ''),'external_retention':retention(d.get('external_retention',0),strict=False)}
def atomic_json(path,d):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,name=tempfile.mkstemp(dir=path.parent)
 try:
  with os.fdopen(fd,'w',encoding='utf-8') as f: json.dump(d,f,ensure_ascii=False); f.flush(); os.fsync(f.fileno())
  os.replace(name,path)
 finally: Path(name).unlink(missing_ok=True)
def external_dir(value):
 p=Path(value).expanduser()
 if not p.is_absolute(): raise ValueError('Informe um caminho absoluto.')
 p=p.resolve(); base=DATA.parent.resolve()
 if p==base or base in p.parents: raise ValueError('Escolha uma pasta fora do diretório de instalação.')
 if not p.is_dir(): raise ValueError('A pasta deve existir e estar acessível.')
 return p/'Controle-de-bois-backups'
def retention(value,strict=True):
 try:
  if isinstance(value,bool) or not re.fullmatch(r'[0-9]+',str(value)): raise ValueError()
  n=int(value)
  if not 0<=n<=10000: raise ValueError()
  return n
 except (ValueError,TypeError):
  if strict: raise ValueError('Retenção externa inválida: informe 0 a 10000 cópias.')
  return 0

BACKUP_NAME=re.compile(r'bovimax-[0-9]{8}-[0-9]{6}-[0-9]{6}\.sqlite3')
def validate_connection(c):
 if c.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]: raise ValueError('Banco SQLite corrompido.')
 if c.execute('PRAGMA foreign_key_check').fetchone(): raise ValueError('Banco com referências inválidas.')
 required={'animals','weights','moves','sales','status_history','meta'}
 tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
 if not required<=tables: raise ValueError('Arquivo não é um backup do Controle de bois.')
 meta=dict(c.execute("SELECT key,value FROM meta WHERE key IN ('config','revision')"))
 if not isinstance(json.loads(meta['config']),dict) or int(meta['revision'])<0: raise ValueError('Metadados inválidos.')
 if c.execute('PRAGMA user_version').fetchone()[0]>=2 and 'audit_events' not in tables: raise ValueError('Tabela de auditoria ausente.')

def open_readonly(path):
 return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)

def validate_backup(path):
 try:
  with closing(open_readonly(path)) as c: validate_connection(c)
 except (sqlite3.Error,KeyError,TypeError) as e: raise ValueError('Backup inválido: '+str(e)) from e

def digest(path):
 with open(path,'rb') as f:
  h=hashlib.sha256()
  for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
  return h.digest()

def prune(folder,keep):
 if not keep:return
 files=sorted((p for p in folder.iterdir() if BACKUP_NAME.fullmatch(p.name) and p.is_file() and not p.is_symlink()),reverse=True)
 if len(files)<=keep:return
 # Keep the newest verified copies; never delete unrelated files or invalid backups.
 valid=[]
 for p in files:
  try: validate_backup(p)
  except (ValueError,OSError): continue
  valid.append(p)
 for p in valid[keep:]: p.unlink()

def external_copy(snapshot):
 st=settings(); value=st['external_backup']
 if not value:return
 tmp=None
 try:
  p=external_dir(value); p.mkdir(exist_ok=True)
  if p.is_symlink() or p.resolve()!=p: raise ValueError('Diretório externo redirecionado.')
  target=p/snapshot.name
  fd,name=tempfile.mkstemp(dir=p,suffix='.partial');os.close(fd);tmp=Path(name)
  shutil.copy2(snapshot,tmp);validate_backup(tmp)
  if digest(snapshot)!=digest(tmp):raise ValueError('Cópia externa divergente (SHA-256).')
  os.replace(tmp,target)
  prune(p,st['external_retention'])
  atomic_json(DATA/'external_status.json',{'ok':True,'message':'Cópia externa verificada: '+str(target),'date':datetime.now().isoformat()})
 except Exception as e:
  atomic_json(DATA/'external_status.json',{'ok':False,'message':str(e),'date':datetime.now().isoformat()})
 finally:
  if tmp is not None:tmp.unlink(missing_ok=True)

def external_status():
 try: return json.loads((DATA/'external_status.json').read_text(encoding='utf-8'))
 except (OSError,ValueError): return {}

def snapshot(db):
 back=DATA/'backups';back.mkdir(parents=True,exist_ok=True)
 p=back/('bovimax-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sqlite3')
 fd,name=tempfile.mkstemp(dir=back,suffix='.partial');os.close(fd);tmp=Path(name)
 try:
  with closing(open_readonly(db)) as src, closing(sqlite3.connect(tmp)) as dst:
   src.execute('BEGIN');validate_connection(src);src.backup(dst)
  validate_backup(tmp);os.replace(tmp,p)
 except sqlite3.Error as e: raise ValueError('Banco inválido: '+str(e)) from e
 finally:tmp.unlink(missing_ok=True)
 external_copy(p)
 # Retention only after a validated copy has been published.
 prune(back,60)
 return p.name
