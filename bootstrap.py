"""Stable executable: dispatch updateable Python code outside the frozen bundle."""
import os, sys, runpy, json, shutil, traceback, importlib.util
from pathlib import Path
# Imports are included by PyInstaller through hidden imports; never import server at startup.
BASE=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'BoviMax'
APP=BASE/'app' if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
os.environ.setdefault('BOVIMAX_DATA',str(BASE/'data'))
os.environ['BOVIMAX_BOOTSTRAP']=str(Path(sys.executable) if getattr(sys,'frozen',False) else Path(__file__).resolve())
def recover():
 journal=APP.parent/'update-rollback'; marker=journal/'manifest.json'
 if not marker.exists(): return
 files=json.loads(marker.read_text(encoding='utf-8'))
 for name,existed in files.items():
  dest=APP/name
  if existed:
   dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(journal/'old'/name,dest)
  else: dest.unlink(missing_ok=True)
 marker.unlink(); shutil.rmtree(journal,ignore_errors=True)
def load_settings(path):
 spec=importlib.util.spec_from_file_location('local_settings',path/'local_settings.py')
 mod=importlib.util.module_from_spec(spec); sys.modules['local_settings']=mod; spec.loader.exec_module(mod)
def main():
 if sys.stdout is None or sys.stderr is None:
  data=Path(os.environ['BOVIMAX_DATA']); data.mkdir(parents=True,exist_ok=True)
  stream=(data/'runtime.log').open('a',encoding='utf-8',buffering=1)
  if sys.stdout is None: sys.stdout=stream
  if sys.stderr is None: sys.stderr=stream
 args=sys.argv[1:]
 if args and args[0]=='--worker':
  # Worker path is supplied only by local trusted launcher. No remote input reaches it.
  path=Path(args[1]); sys.argv=[str(path)]+args[2:]; sys.path.insert(0,str(path.parent)); load_settings(path.parent); runpy.run_path(str(path),run_name='__main__'); return
 if os.name=='nt':
  import ctypes
  mutex=ctypes.windll.kernel32.CreateMutexW(None,False,'ControleDeBoisLauncher')
 if (APP.parent/'update-rollback'/'manifest.json').exists():
  with open(APP.parent/'launch.lock','a+b') as lock:
   if os.name=='nt':
    import msvcrt
    lock.seek(0); lock.write(b'0'); lock.flush(); lock.seek(0)
    try: msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    except OSError: return
   recover()
 sys.path.insert(0,str(APP)); load_settings(APP); sys.argv=[str(APP/'updater.py')]+args
 runpy.run_path(str(APP/'updater.py'),run_name='__main__')
if __name__=='__main__':
 try: main()
 except Exception:
  p=Path(os.environ['BOVIMAX_DATA']); p.mkdir(parents=True,exist_ok=True)
  with (p/'launcher.log').open('a',encoding='utf-8') as f: f.write(traceback.format_exc())
  if '--worker' not in sys.argv:
   try:
    from tkinter import messagebox
    messagebox.showerror('Controle de bois','Falha na inicialização. Consulte launcher.log na pasta de dados.')
   except Exception: pass
  sys.exit(1)
