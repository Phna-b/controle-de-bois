"""Atualizador local: somente releases do repositório configurado."""
import hashlib, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, zipfile, traceback
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from datetime import datetime
ROOT=Path(__file__).resolve().parent
REPO='Phna-b/controle-de-bois'
from local_settings import DATA, settings, snapshot, atomic_json
LEGACY_FILES=('updater.py','local_settings.py','index.html','server.py','prepare.py','version.json','vendor/carbon.css','vendor/xlsx.js','vendor/CARBON-LICENSE.txt')
ASSET_FILES=('assets/admin.css', 'assets/admin.js', 'assets/animal-list.js', 'assets/app.css', 'assets/core.js', 'assets/dashboard.js', 'assets/finance-reports.js', 'assets/main.js', 'assets/operations.js', 'assets/records.js', 'assets/shell.js', 'assets/table-layout.js', 'assets/table-search.js', 'assets/theme-init.js')
FILES=LEGACY_FILES+ASSET_FILES

def worker_command(path,*args):
 if getattr(sys,'frozen',False): return [sys.executable,'--worker',str(path),*args]
 return [sys.executable,str(path),*args]
def recover():
 journal=ROOT.parent/'update-rollback'; marker=journal/'manifest.json'
 if not marker.exists(): return
 files=json.loads(marker.read_text(encoding='utf-8'))
 for name,existed in files.items():
  dest=ROOT/name
  if existed:
   dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(journal/'old'/name,dest)
  else: dest.unlink(missing_ok=True)
 marker.unlink(); shutil.rmtree(journal,ignore_errors=True)
def get(url,limit):
 with urlopen(Request(url,headers={'User-Agent':'Controle-de-bois-updater'}),timeout=6) as r:
  b=r.read(limit+1)
  if len(b)>limit: raise ValueError('Arquivo excede limite')
  return b
def ver(s):
 if not re.fullmatch(r'v?\d+\.\d+\.\d+',s): raise ValueError('Versão inválida')
 return tuple(map(int,s.lstrip('v').split('.')))
# Trust anchor: generated once by the repository owner, never downloaded from a release.
SIGNING_MODULUS = "b089b03954020def1237ea92b9a8a3848ba9e862689f7cd0261e291415eaf67ebc53bf6320abbf5d9520b4ce48ea44cf1e1941f338cdecb5d40ec212fd522a08ae3e580316b85fa22545a28e4238725dc18a16d9d889adc3eb0eaae16dd6227c6e4f7ead0397b535c1771ed890bed3aa4e19e9c59ac312ebce9cf75930b31c9063d630183c1cf516f9e19b322adc1912250ebb0ccdf835b8565c1eeb484150f7c56998fb928f19472dc0419ff21231f7391ffccb3c92186865612a888a01073b9307ce066f33ef9971fe4f68953b3585f4b4ee499f867f108c1d1cdb1af57f2ea1d2d0b2ee8febe4244854e552edd4f3a00f6310984d547426af4eb8c2b6ef5d9ac9fb70041489140f8ec3b3d56445b959164b7a67d36b03cb69a089949ebc77c7348484590e18c662976278e93ac1f8c171fae5f76fa2324f9b74c66f7a67aa3401725515410bcc01182dcf63ccccf43cd194788b930e41f5a71d55a9aa6f9f6dd42d839fb9e86e1795910005921c0e9f653224006749fa17e48ba6a22c935d"
SIGNING_EXPONENT = 65537

def verify_manifest(raw, signature, modulus=None):
 # RSA PKCS#1 v1.5 / SHA-256, strict complete encoded-message comparison.
 import hmac
 n=int(SIGNING_MODULUS,16) if modulus is None else modulus
 if n.bit_length()<3072 or n.bit_length()>4096 or n%2==0: raise ValueError('Chave pública inválida')
 size=(n.bit_length()+7)//8
 if len(signature)!=size or int.from_bytes(signature,'big')>=n: raise ValueError('Assinatura digital inválida')
 digest_info=bytes.fromhex('3031300d060960864801650304020105000420')+hashlib.sha256(raw).digest()
 expected=b'\x00\x01'+b'\xff'*(size-len(digest_info)-3)+b'\x00'+digest_info
 actual=pow(int.from_bytes(signature,'big'),SIGNING_EXPONENT,n).to_bytes(size,'big')
 if not hmac.compare_digest(actual,expected): raise ValueError('Assinatura digital inválida')

def latest_release():
 if SIGNING_MODULUS=='CONFIGURE_PUBLIC_KEY': raise ValueError('Chave pública de atualização não configurada')
 # No unsigned fallback, including on HTTP 404.
 base=f'https://github.com/{REPO}/releases/latest/download/'
 raw=get(base+'update-manifest.json',64_000)
 signature=get(base+'update-manifest.sig',1024)
 verify_manifest(raw,signature)
 m=json.loads(raw); tag=m['tag_name']
 if m.get('format')!=1 or m.get('repository')!=REPO or not re.fullmatch(r'v\d+\.\d+\.\d+',tag): raise ValueError('Manifesto inválido')
 name='controle-de-bois-modular-update.zip'; digest=m['sha256']
 if not re.fullmatch(r'[0-9a-f]{64}',digest) or m['files'][name]!=digest: raise ValueError('SHA-256 inválido')
 return {'tag_name':tag,'draft':False,'prerelease':False,'assets':[{'name':name,'browser_download_url':f'https://github.com/{REPO}/releases/download/{tag}/{name}','digest':'sha256:'+digest}]}

def update(status=print, confirm=lambda tag: input(f"Nova versão {tag}. Instalar? [S/n] ").strip().lower() in ("", "s", "sim")):
 current=json.loads((ROOT/'version.json').read_text())['version']
 status('Verificando atualizações...')
 try:
  release=latest_release()
 except (OSError, TimeoutError) as e:
  status('Consulta indisponível: '+str(e)+' | Iniciando offline.'); return False
 tag=release['tag_name']
 if release.get('draft') or release.get('prerelease') or ver(tag)<=ver(current):
  status('Nenhuma atualização disponível.'); return False
 assets={a['name']:a for a in release['assets']}; a=assets['controle-de-bois-modular-update.zip']; prefix=f'https://github.com/{REPO}/releases/download/{tag}/'
 if a['browser_download_url']!=prefix+'controle-de-bois-modular-update.zip': raise ValueError('Origem inválida')
 if not confirm(tag):
  status('Atualização adiada.'); return False
 status('Baixando a nova versão...')
 raw=get(a['browser_download_url'],50_000_000)
 status('Validando SHA-256 do pacote assinado...')
 digest=a.get('digest') or ''
 if not digest.startswith('sha256:') or hashlib.sha256(raw).hexdigest()!=digest[7:]: raise ValueError('Digest ausente ou inválido')
 with tempfile.TemporaryDirectory(dir=ROOT.parent) as tmp:
  t=Path(tmp); (t/'pkg.zip').write_bytes(raw); stage=t/'stage'; stage.mkdir(); old=t/'old'; old.mkdir()
  with zipfile.ZipFile(t/'pkg.zip') as z:
   if sorted(z.namelist())!=sorted(FILES) or sum(i.file_size for i in z.infolist())>100_000_000: raise ValueError('Pacote inválido')
   for name in FILES:
    p=stage/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(z.read(name))
  if ver(json.loads((stage/'version.json').read_text())['version'])!=ver(tag): raise ValueError('Versão divergente')
  for name in ('updater.py','local_settings.py','server.py'): compile((stage/name).read_bytes(),name,'exec')
  status('Testando a nova versão...')
  env=dict(os.environ,BOVIMAX_DATA=str(t/'testdata'))
  subprocess.run(worker_command(stage/'server.py','--test'),env=env,check=True,timeout=30,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
  status('Protegendo o banco de dados...')
  if (DATA/'bovimax.sqlite3').exists(): snapshot(DATA/'bovimax.sqlite3')
  status('Instalando atualização...')
  journal=ROOT.parent/'update-rollback'; shutil.rmtree(journal,ignore_errors=True); journal.mkdir()
  manifest={}
  for name in FILES:
   p=ROOT/name; q=journal/'old'/name; manifest[name]=p.exists()
   if p.exists(): q.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(p,q)
  atomic_json(journal/'manifest.json',manifest)
  try:
   for name in FILES:
    p=ROOT/name; p.parent.mkdir(parents=True,exist_ok=True); os.replace(stage/name,p)
  except Exception:
   recover(); raise
  # Commit marker removed only after all replacements succeeded.
  (journal/'manifest.json').unlink(); shutil.rmtree(journal,ignore_errors=True)
 status('Atualização instalada.'); return True
def graphical_main():
 import socket, tkinter as tk, queue, threading, webbrowser
 from tkinter import ttk, messagebox
 with socket.socket() as sock:
  if sock.connect_ex(('127.0.0.1',8765))==0:
   webbrowser.open('http://127.0.0.1:8765'); return
 lock=open(ROOT.parent/'launch.lock','a+b')
 if os.name=='nt':
  import msvcrt
  lock.seek(0); lock.write(b'0'); lock.flush(); lock.seek(0)
  try: msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
  except OSError: lock.close(); return
 recover()
 root=tk.Tk(); root.title('Controle de bois | Inicialização'); root.geometry('650x440'); root.resizable(False,False); root.configure(bg='#f4f4f4')
 root.option_add('*Font', ('Segoe UI',11))
 tk.Label(root,text='Controle de bois',bg='#161616',fg='white',font=('Segoe UI',16,'bold'),anchor='w',padx=22,pady=16).pack(fill='x')
 frame=tk.Frame(root,bg='#f4f4f4',padx=24,pady=18); frame.pack(fill='both',expand=True)
 version=tk.StringVar(value='Versão instalada: '+json.loads((ROOT/'version.json').read_text())['version'])
 tk.Label(frame,textvariable=version,bg='#f4f4f4',fg='#525252',anchor='w').pack(fill='x')
 title=tk.StringVar(value='Verificando atualizações...'); tk.Label(frame,textvariable=title,bg='#f4f4f4',fg='#161616',font=('Segoe UI',15,'bold'),anchor='w',wraplength=590,justify='left').pack(fill='x',pady=(16,10))
 bar=ttk.Progressbar(frame,mode='indeterminate'); bar.pack(fill='x'); bar.start(12)
 detail=tk.StringVar(value='Se estiver sem internet, o sistema abrirá normalmente.'); tk.Label(frame,textvariable=detail,bg='#f4f4f4',fg='#525252',wraplength=590,justify='left',anchor='w').pack(fill='x',pady=12)
 buttons=tk.Frame(frame,bg='#f4f4f4'); buttons.pack(fill='x',side='bottom')
 events=queue.Queue(); decision=queue.Queue(); proc=None; busy=True; log=None
 data=Path(os.environ.get('BOVIMAX_DATA',str(ROOT.parent/'data'))); data.mkdir(parents=True,exist_ok=True)
 (DATA/'update_request.json').unlink(missing_ok=True)
 def record(msg):
  try:
   with (data/'launcher.log').open('a',encoding='utf-8') as f: f.write(datetime.now().isoformat()+' '+msg+'\n')
  except OSError: pass
 def status(msg): record(msg); events.put(('status',msg))
 def confirm(tag):
  if settings()['auto_update']: return True
  events.put(('confirm',tag)); return decision.get()
 def worker():
  try:
   changed=update(status,confirm)
  except Exception as e:
   record(traceback.format_exc()); events.put(('update_error',str(e))); return
  events.put(('start',changed))
 def show_log():
  path=data/'launcher.log'
  try:
   if os.name=='nt': os.startfile(str(path))
   else:
    window=tk.Toplevel(root); window.title('Log de atualização'); view=tk.Text(window,wrap='word'); view.pack(fill='both',expand=True); view.insert('1.0',path.read_text(encoding='utf-8',errors='replace')); view.config(state='disabled')
  except Exception as e: messagebox.showerror('Log',str(e),parent=root)
 def retry():
  nonlocal busy
  busy=True; retrybtn.pack_forget(); continuebtn.pack_forget(); close.config(state='disabled'); bar.config(mode='indeterminate'); bar.start(12); title.set('Verificando atualizações...'); detail.set('Consultando o GitHub.'); threading.Thread(target=worker,daemon=True).start()
 def continue_old():
  retrybtn.pack_forget(); continuebtn.pack_forget(); events.put(('start',False))
 def stop():
  nonlocal busy
  if busy: return
  if proc is not None and proc.poll() is None:
   if not messagebox.askyesno('Encerrar','Encerrar o servidor local? Salve suas alterações no navegador antes.',parent=root): return
   proc.terminate()
   try: proc.wait(timeout=8)
   except subprocess.TimeoutExpired: proc.kill(); proc.wait()
  if log: log.close()
  lock.close(); root.destroy()
 def poll():
  nonlocal proc,busy,log
  try:
   while True:
    kind,value=events.get_nowait()
    if kind=='status': title.set(value)
    elif kind=='confirm':
     bar.stop(); answer=messagebox.askyesno('Atualização disponível',f'Nova versão {value} disponível.\n\nInstalar agora? Seus dados serão preservados.',parent=root); decision.put(answer); bar.start(12)
    elif kind=='update_error':
     bar.stop(); bar.config(mode='determinate',value=0); current=json.loads((ROOT/'version.json').read_text())['version']; version.set('Versão instalada: '+current); title.set('Não foi possível atualizar'); detail.set('Motivo: '+value[:260]+'\nA versão '+current+' permanece instalada. Você pode tentar novamente ou continuar sem atualizar.'); record('Versão mantida: '+current); retrybtn.pack(side='left',padx=4); continuebtn.pack(side='left',padx=4); close.config(state='normal'); busy=False
    elif kind=='start':
     busy=True; close.config(state='disabled'); retrybtn.pack_forget(); continuebtn.pack_forget()
     if value:
      bar.stop(); bar.config(mode='determinate',value=100); messagebox.showinfo('Atualização concluída','Nova versão instalada: '+json.loads((ROOT/'version.json').read_text())['version'],parent=root)
     version.set('Versão instalada: '+json.loads((ROOT/'version.json').read_text())['version']); title.set('Iniciando o sistema...')
     try:
      log=(data/'server.log').open('ab'); proc=subprocess.Popen(worker_command(ROOT/'server.py','--no-browser'),stdout=log,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)); root.after(200,lambda: ready(0))
     except Exception as e: failed(str(e))
  except queue.Empty: pass
  if not busy and proc is not None and proc.poll() is None and (DATA/'update_request.json').exists():
   (DATA/'update_request.json').unlink(missing_ok=True)
   proc.terminate()
   try: proc.wait(timeout=8)
   except subprocess.TimeoutExpired: proc.kill(); proc.wait()
   if log: log.close()
   lock.close(); root.destroy()
   cmd=[sys.executable] if getattr(sys,'frozen',False) else [sys.executable,str(ROOT/'updater.py')]
   subprocess.Popen(cmd,env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT='1'),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)); return
  root.after(100,poll)
 def failed(msg):
  nonlocal busy
  busy=False; bar.stop(); title.set('Não foi possível iniciar'); detail.set(msg+' | Consulte server.log.'); close.config(state='normal')
 def ready(attempt):
  nonlocal busy
  if proc.poll() is not None: failed('O servidor foi encerrado.'); return
  with socket.socket() as sock:
   ok=sock.connect_ex(('127.0.0.1',8765))==0
  if not ok:
   if attempt>=100: failed('Tempo limite de inicialização.'); return
   root.after(200,lambda:ready(attempt+1)); return
  busy=False; bar.stop(); bar.config(mode='determinate',maximum=100,value=100); title.set('Sistema em execução'); detail.set('O navegador pode ser fechado sem encerrar o servidor. Use Configurações para buscar e instalar atualizações.'); close.config(state='normal'); openbtn.config(state='normal'); webbrowser.open('http://127.0.0.1:8765'); root.iconify()
 openbtn=tk.Button(buttons,text='Abrir sistema',bg='#0f62fe',fg='white',relief='flat',padx=15,pady=8,state='disabled',command=lambda:webbrowser.open('http://127.0.0.1:8765')); openbtn.pack(side='left')
 close=tk.Button(buttons,text='Encerrar sistema',bg='#393939',fg='white',relief='flat',padx=15,pady=8,state='disabled',command=stop); close.pack(side='right')
 retrybtn=tk.Button(buttons,text='Tentar novamente',bg='#0f62fe',fg='white',command=retry)
 continuebtn=tk.Button(buttons,text='Continuar sem atualizar',command=continue_old)
 tk.Button(buttons,text='Ver log',command=show_log).pack(side='left',padx=4)
 root.protocol('WM_DELETE_WINDOW',stop); root.after(100,poll); threading.Thread(target=worker,daemon=True).start(); root.mainloop()
if __name__=='__main__': graphical_main()
