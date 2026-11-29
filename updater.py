"""Atualizador local: somente releases do repositório configurado."""
import hashlib, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, zipfile
from pathlib import Path
from urllib.request import Request, urlopen
from datetime import datetime
ROOT=Path(__file__).resolve().parent
REPO='Phna-b/controle-de-bois'
FILES=('index.html','server.py','prepare.py','version.json','vendor/carbon.css','vendor/xlsx.js','vendor/CARBON-LICENSE.txt')
def get(url,limit):
 with urlopen(Request(url,headers={'User-Agent':'Controle-de-bois-updater'}),timeout=6) as r:
  b=r.read(limit+1)
  if len(b)>limit: raise ValueError('Arquivo excede limite')
  return b
def ver(s):
 if not re.fullmatch(r'v?\d+\.\d+\.\d+',s): raise ValueError('Versão inválida')
 return tuple(map(int,s.lstrip('v').split('.')))
def update():
 current=json.loads((ROOT/'version.json').read_text())['version']
 print('Verificando atualizações...',flush=True)
 release=json.loads(get(f'https://api.github.com/repos/{REPO}/releases/latest',2_000_000))
 tag=release['tag_name']
 if release.get('draft') or release.get('prerelease') or ver(tag)<=ver(current): return
 assets={a['name']:a for a in release['assets']}; a=assets['controle-de-bois-update.zip']; prefix=f'https://github.com/{REPO}/releases/download/{tag}/'
 if a['browser_download_url']!=prefix+'controle-de-bois-update.zip': raise ValueError('Origem inválida')
 if input(f'Nova versão {tag}. Instalar? [S/n] ').strip().lower() not in ('','s','sim'): return
 raw=get(a['browser_download_url'],50_000_000)
 digest=a.get('digest') or ''
 if not digest.startswith('sha256:') or hashlib.sha256(raw).hexdigest()!=digest[7:]: raise ValueError('Digest ausente ou inválido')
 with tempfile.TemporaryDirectory(dir=ROOT.parent) as tmp:
  t=Path(tmp); (t/'pkg.zip').write_bytes(raw); stage=t/'stage'; stage.mkdir(); old=t/'old'; old.mkdir()
  with zipfile.ZipFile(t/'pkg.zip') as z:
   if sorted(z.namelist())!=sorted(FILES) or sum(i.file_size for i in z.infolist())>100_000_000: raise ValueError('Pacote inválido')
   for name in FILES:
    p=stage/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(z.read(name))
  if ver(json.loads((stage/'version.json').read_text())['version'])!=ver(tag): raise ValueError('Versão divergente')
  env=dict(os.environ,BOVIMAX_DATA=str(t/'testdata'))
  subprocess.run([sys.executable,str(stage/'server.py'),'--test'],env=env,check=True,timeout=30,stdout=subprocess.DEVNULL)
  data=Path(os.environ.get('BOVIMAX_DATA',str(ROOT.parent/'data'))); db=data/'bovimax.sqlite3'
  if db.exists():
   back=data/'backups'; back.mkdir(exist_ok=True); dest=back/('bovimax-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sqlite3')
   with sqlite3.connect(db) as src, sqlite3.connect(dest) as dst: src.backup(dst)
  changed=[]
  try:
   for name in FILES:
    p=ROOT/name; q=old/name; q.parent.mkdir(parents=True,exist_ok=True)
    if p.exists(): shutil.copy2(p,q)
    p.parent.mkdir(parents=True,exist_ok=True); changed.append(name); os.replace(stage/name,p)
  except Exception:
   for name in reversed(changed):
    p=ROOT/name; q=old/name
    if q.exists(): os.replace(q,p)
    else: p.unlink(missing_ok=True)
   raise
 print('Atualização instalada.',flush=True)
if __name__=='__main__':
 import socket
 # Não alterar arquivos se o servidor estiver em execução.
 with socket.socket() as s:
  if s.connect_ex(('127.0.0.1',8765))==0:
   import webbrowser; webbrowser.open('http://127.0.0.1:8765'); sys.exit(0)
 lock=open(ROOT.parent/'launch.lock','a+b')
 if os.name=='nt':
  import msvcrt
  lock.seek(0); lock.write(b'0'); lock.flush(); lock.seek(0)
  try: msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
  except OSError: sys.exit('Aplicação já iniciando.')
 try: update()
 except Exception as e: print('Atualização indisponível; continuando offline:',e,flush=True)
 subprocess.call([sys.executable,str(ROOT/'server.py')])
