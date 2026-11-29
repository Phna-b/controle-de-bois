"""Settings and independent SQLite snapshots, shared by server and launcher."""
import os, json, sqlite3, tempfile, shutil
from pathlib import Path
from datetime import datetime
DATA=Path(os.environ.get('BOVIMAX_DATA',str(Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'BoviMax'/'data')))
SETTINGS=DATA/'local_settings.json'
def settings():
 try: d=json.loads(SETTINGS.read_text(encoding='utf-8'))
 except (OSError,ValueError): d={}
 return {'auto_update':d.get('auto_update') is True,'external_backup':str(d.get('external_backup') or '')}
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
def external_copy(snapshot):
 value=settings()['external_backup']
 if not value: return
 try:
  p=external_dir(value); p.mkdir(exist_ok=True)
  target=p/snapshot.name; tmp=target.with_suffix('.partial'); shutil.copy2(snapshot,tmp); os.replace(tmp,target)
  atomic_json(DATA/'external_status.json',{'ok':True,'message':'Cópia externa criada: '+str(target),'date':datetime.now().isoformat()})
 except Exception as e:
  atomic_json(DATA/'external_status.json',{'ok':False,'message':str(e),'date':datetime.now().isoformat()})
def external_status():
 try: return json.loads((DATA/'external_status.json').read_text(encoding='utf-8'))
 except (OSError,ValueError): return {}
def snapshot(db):
 back=DATA/'backups'; back.mkdir(parents=True,exist_ok=True)
 p=back/('bovimax-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sqlite3')
 try:
  with sqlite3.connect(db) as src, sqlite3.connect(p) as dst: src.backup(dst)
 except Exception: p.unlink(missing_ok=True); raise
 external_copy(p)
 for old in sorted(back.glob('bovimax-*.sqlite3'),reverse=True)[60:]: old.unlink()
 return p.name
