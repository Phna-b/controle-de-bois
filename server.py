import os, sys, json, sqlite3, threading, webbrowser, re, secrets
from pathlib import Path
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get('BOVIMAX_DATA',str(Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'BoviMax'/'data')))
DATA.mkdir(parents=True,exist_ok=True); BACK=DATA/'backups'; BACK.mkdir(exist_ok=True)
DB=DATA/'bovimax.sqlite3'; LOCK=threading.RLock(); TOKEN=secrets.token_hex(24); PORT=8765
KEYS=('animals','weights','moves','sales'); DEFAULT={'days':30,'target':450,'farms':'','breeds':'','pastures':''}
def connect():
 c=sqlite3.connect(DB); c.execute('PRAGMA foreign_keys=ON'); return c

def init():
 with connect() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS animals(id TEXT PRIMARY KEY, ferro TEXT NOT NULL UNIQUE, status TEXT NOT NULL, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS weights(id TEXT PRIMARY KEY, ferro TEXT NOT NULL REFERENCES animals(ferro), date TEXT NOT NULL, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS moves(id TEXT PRIMARY KEY, ferro TEXT NOT NULL REFERENCES animals(ferro), date TEXT NOT NULL, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sales(id TEXT PRIMARY KEY, ferro TEXT REFERENCES animals(ferro), date TEXT NOT NULL, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS status_history(ferro TEXT REFERENCES animals(ferro), seq INTEGER, payload TEXT NOT NULL, PRIMARY KEY(ferro,seq));
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
INSERT OR IGNORE INTO meta VALUES('revision','0');''')
  c.execute('INSERT OR IGNORE INTO meta VALUES(?,?)',('config',json.dumps(DEFAULT)))

def state():
 with connect() as c:
  d={k:[json.loads(r[0]) for r in c.execute('SELECT payload FROM '+k+' ORDER BY rowid')] for k in KEYS}
  for a in d['animals']: a['statusHistory']=[json.loads(r[0]) for r in c.execute('SELECT payload FROM status_history WHERE ferro=? ORDER BY seq',(a['ferro'],))]
  d['config']=json.loads(c.execute("SELECT value FROM meta WHERE key='config'").fetchone()[0]); return d,int(c.execute("SELECT value FROM meta WHERE key='revision'").fetchone()[0])
def backup():
 p=BACK/('bovimax-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sqlite3')
 with connect() as src, sqlite3.connect(p) as dst: src.backup(dst)
 for old in sorted(BACK.glob('bovimax-*.sqlite3'),reverse=True)[60:]: old.unlink()
 return p.name

def valid_date(v):
 try: return datetime.strptime(v,'%Y-%m-%d').strftime('%Y-%m-%d')==v
 except (ValueError,TypeError): return False

def write(d,rev,importing=False):
 old,current=state()
 if rev!=current: raise ValueError('Base alterada em outra janela. Recarregue a página.')
 if not isinstance(d.get('config'),dict): raise ValueError('Configuração inválida')
 previous={a['id']:a for a in old['animals']}; ferros=set()
 for k in KEYS:
  if not isinstance(d.get(k),list): raise ValueError('Estrutura inválida: '+k)
  ids=set()
  for r in d[k]:
   if not isinstance(r,dict) or not re.fullmatch('[a-zA-Z0-9_-]+',str(r.get('id',''))) or r['id'] in ids: raise ValueError('ID inválido ou duplicado')
   ids.add(r['id'])
   if k=='animals':
    f=r.get('ferro'); s=r.get('status'); h=r.get('statusHistory',[])
    if not isinstance(f,str) or not f.strip() or f in ferros: raise ValueError('Ferro vazio ou duplicado')
    if s not in ('Vivo','Vendido','Abatido','Morto','Inativo'): raise ValueError('Status inválido')
    if not importing:
     p=previous.get(r['id'])
     if not p and (s!='Vivo' or len(h)!=1 or h[0].get('to')!='Vivo'): raise ValueError('Novo boi deve nascer Vivo')
     if p:
      ph=p.get('statusHistory',[])
      if h[:len(ph)]!=ph: raise ValueError('Histórico de status não pode ser alterado')
      if s!=p['status']:
       if p['status']!='Vivo' or s not in ('Vendido','Abatido','Morto') or len(h)!=len(ph)+1 or h[-1].get('to')!=s or h[-1].get('from')!='Vivo' or not h[-1].get('reason','').strip() or not valid_date(h[-1].get('date')): raise ValueError('Transição de status inválida')
      elif h!=ph: raise ValueError('Histórico inconsistente')
    ferros.add(f)
   else:
    if (k!='sales' or r.get('ferro')) and r.get('ferro') not in ferros: raise ValueError('Ferro sem cadastro')
    if not valid_date(r.get('date')): raise ValueError('Data inválida')
    if k=='weights' and not 0<float(r.get('weight',0))<10000: raise ValueError('Peso inválido')
 if not importing:
  newids={a['id'] for a in d['animals']}
  for a in old['animals']:
   if a['id'] not in newids and (a['status']!='Vivo' or len(a.get('statusHistory',[]))>1 or any(r.get('ferro')==a['ferro'] for k in KEYS[1:] for r in old[k])): raise ValueError('Boi possui histórico')
 backup() # snapshot anterior; inclusive antes de importações
 with connect() as c:
  for k in ('status_history','weights','moves','sales','animals'): c.execute('DELETE FROM '+k)
  for a in d['animals']:
   payload={k:v for k,v in a.items() if k!='statusHistory'}
   c.execute('INSERT INTO animals VALUES(?,?,?,?)',(a['id'],a['ferro'],a['status'],json.dumps(payload,ensure_ascii=False)))
   for i,h in enumerate(a.get('statusHistory',[])): c.execute('INSERT INTO status_history VALUES(?,?,?)',(a['ferro'],i,json.dumps(h,ensure_ascii=False)))
  for k in KEYS[1:]:
   for r in d[k]: c.execute('INSERT INTO '+k+' VALUES(?,?,?,?)',(r['id'],r.get('ferro') or None,r['date'],json.dumps(r,ensure_ascii=False)))
  c.execute("UPDATE meta SET value=? WHERE key='config'",(json.dumps(d['config'],ensure_ascii=False),)); c.execute("UPDATE meta SET value=? WHERE key='revision'",(str(current+1),))
 return current+1

class Handler(BaseHTTPRequestHandler):
 def send(self,obj,code=200):
  b=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(code); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b)
 def allowed(self): return self.headers.get('Host')==f'127.0.0.1:{PORT}'
 def do_GET(self):
  if not self.allowed(): return self.send({'error':'Host inválido'},403)
  path=urlparse(self.path).path
  with LOCK:
   if path=='/api/state':
    d,r=state(); return self.send({'data':d,'revision':r,'token':TOKEN})
   if path=='/api/backups': return self.send({'path':str(DATA),'files':[p.name for p in sorted(BACK.glob('*.sqlite3'),reverse=True)],'carbon':(ROOT/'vendor/carbon.css').exists()})
  if path=='/': p=ROOT/'index.html'
  elif path=='/vendor/carbon.css': p=ROOT/'vendor/carbon.css'
  elif path=='/vendor/xlsx.js': p=ROOT/'vendor/xlsx.js'
  else: return self.send({'error':'Não encontrado'},404)
  if not p.exists(): return self.send({'error':'Dependência não instalada'},404)
  self.send_response(200); self.send_header('Content-Type',{'html':'text/html; charset=utf-8','css':'text/css','js':'application/javascript'}[p.suffix[1:]]); self.end_headers(); self.wfile.write(p.read_bytes())
 def do_POST(self):
  if not self.allowed() or self.headers.get('X-BoviMax-Token')!=TOKEN: return self.send({'error':'Acesso negado'},403)
  try:
   length=int(self.headers.get('Content-Length','0'))
   if not 0<length<100_000_000: raise ValueError('Tamanho inválido')
   d=json.loads(self.rfile.read(length)); path=urlparse(self.path).path
   with LOCK:
    if path=='/api/state': return self.send({'revision':write(d['data'],d['revision'],d.get('importing',False))})
    if path=='/api/backup': return self.send({'file':backup()})
    if path=='/api/restore':
     name=d['file']; p=BACK/name
     if p.name!=name or not re.fullmatch(r'bovimax-[0-9-]+\.sqlite3',name) or not p.is_file(): raise ValueError('Backup inválido')
     if d['revision']!=state()[1]: raise ValueError('Recarregue a página')
     with sqlite3.connect(':memory:') as src:
      with sqlite3.connect(p) as disk: disk.backup(src)
      if src.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise ValueError('Backup corrompido')
      rev=state()[1]; backup()
      with connect() as dst: src.backup(dst); dst.execute("UPDATE meta SET value=? WHERE key='revision'",(str(rev+1),))
     return self.send({'ok':True})
   return self.send({'error':'Não encontrado'},404)
  except Exception as e: return self.send({'error':str(e)},400)
if __name__=='__main__':
 init()
 if '--test' in sys.argv: print(state()); sys.exit()
 server=ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
 print('Controle de bois: http://127.0.0.1:8765 | Dados:',DATA,flush=True)
 if '--no-browser' not in sys.argv: threading.Timer(.5,lambda:webbrowser.open('http://127.0.0.1:8765')).start()
 server.serve_forever()
