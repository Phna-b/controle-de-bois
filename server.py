from contextlib import closing
import os, sys, json, sqlite3, threading, webbrowser, re, secrets, math
from pathlib import Path
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from datetime import timezone
from local_settings import settings, atomic_json, external_dir, external_status, snapshot, retention, validate_backup, validate_connection, open_readonly
ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get('BOVIMAX_DATA',str(Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'BoviMax'/'data')))
DATA.mkdir(parents=True,exist_ok=True); BACK=DATA/'backups'; BACK.mkdir(exist_ok=True)
DB=DATA/'bovimax.sqlite3'; LOCK=threading.RLock(); TOKEN=secrets.token_hex(24); PORT=8765
KEYS=('animals','weights','moves','sales'); DEFAULT={'days':30,'target':450,'farms':'','breeds':'','pastures':''}
VERSION=json.loads((ROOT/'version.json').read_text(encoding='utf-8'))['version']
# Legacy update packages embed a read-only copy of these assets at build time.
EMBEDDED_ASSETS={}
ASSET_NAMES=('assets/admin.css', 'assets/admin.js', 'assets/animal-list.js', 'assets/app.css', 'assets/core.js', 'assets/dashboard.js', 'assets/finance-reports.js', 'assets/main.js', 'assets/operations.js', 'assets/records.js', 'assets/shell.js', 'assets/table-layout.js', 'assets/table-search.js', 'assets/theme-init.js')
UPDATE_LOG=DATA/'update_history.json'
UPDATE_LOCK=threading.RLock()
def update_history():
 with UPDATE_LOCK:
  try: return json.loads(UPDATE_LOG.read_text(encoding='utf-8'))
  except (OSError, ValueError): return []
def update_event(kind,message,**extra):
 with UPDATE_LOCK:
  rows=update_history(); rows.insert(0,dict(kind=kind,message=message,date=datetime.now(timezone.utc).isoformat(),version=VERSION,**extra))
  tmp=UPDATE_LOG.with_suffix('.tmp'); tmp.write_text(json.dumps(rows[:100],ensure_ascii=False),encoding='utf-8'); os.replace(tmp,UPDATE_LOG)
def observe_version():
 with UPDATE_LOCK:
  old=next((r for r in update_history() if r.get('kind')=='version'),None)
  if not old or old.get('version')!=VERSION: update_event('version','Versão observada ao iniciar o servidor')
def check_update():
 try:
  from updater import latest_release
  release=latest_release(); tag=release['tag_name']
  if not re.fullmatch(r'v\d+\.\d+\.\d+',tag) or release.get('draft') or release.get('prerelease'): raise ValueError('Versão inválida')
  available=tuple(map(int,tag[1:].split('.')))>tuple(map(int,VERSION.split('.')))
  result={'available':available,'latest':tag,'message':('Nova versão disponível. Clique em Instalar atualização para reiniciar o sistema.' if available else 'Você está com a versão estável mais recente.')}
 except Exception:
  result={'available':False,'latest':None,'message':'Não foi possível consultar o GitHub. O aplicativo continua funcionando offline.'}
 update_event('check',result['message'],latest=result['latest']); return result
class ClosingConnection(sqlite3.Connection):
 def __exit__(self,*args):
  try: return super().__exit__(*args)
  finally: self.close()

def connect():
 c=sqlite3.connect(DB,factory=ClosingConnection); c.execute('PRAGMA foreign_keys=ON'); return c

def ensure_indexes(c):
 # Non-unique indexes preserve historical duplicates and existing identifiers.
 for table in ('weights','moves','sales'):
  c.execute(f'CREATE INDEX IF NOT EXISTS idx_{table}_ferro_date ON {table}(ferro,date)')
 c.execute('CREATE INDEX IF NOT EXISTS idx_animals_status ON animals(status)')
 c.execute('PRAGMA optimize')

SCHEMA_VERSION=2

def migrate(c):
 version=c.execute('PRAGMA user_version').fetchone()[0]
 if version>SCHEMA_VERSION: raise ValueError('Banco de dados de versão mais recente; atualize o aplicativo.')
 if version==SCHEMA_VERSION: return
 c.execute('BEGIN IMMEDIATE')
 try:
  if version<1:
   for sql in (
    "CREATE TABLE IF NOT EXISTS animals(id TEXT PRIMARY KEY, ferro TEXT NOT NULL UNIQUE, status TEXT NOT NULL, payload TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS weights(id TEXT PRIMARY KEY, ferro TEXT NOT NULL REFERENCES animals(ferro), date TEXT NOT NULL, payload TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS moves(id TEXT PRIMARY KEY, ferro TEXT NOT NULL REFERENCES animals(ferro), date TEXT NOT NULL, payload TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS sales(id TEXT PRIMARY KEY, ferro TEXT REFERENCES animals(ferro), date TEXT NOT NULL, payload TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS status_history(ferro TEXT REFERENCES animals(ferro), seq INTEGER, payload TEXT NOT NULL, PRIMARY KEY(ferro,seq))",
    "CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)",
    "INSERT OR IGNORE INTO meta VALUES('revision','0')"):
    c.execute(sql)
   c.execute('INSERT OR IGNORE INTO meta VALUES(?,?)',('config',json.dumps(DEFAULT)))
   ensure_indexes(c)
   c.execute('PRAGMA user_version=1')
  if version<2:
   c.execute("CREATE TABLE IF NOT EXISTS audit_events(event_id INTEGER PRIMARY KEY AUTOINCREMENT, recorded_at TEXT NOT NULL, revision INTEGER NOT NULL, source TEXT NOT NULL, entity TEXT NOT NULL, record_id TEXT NOT NULL, operation TEXT NOT NULL CHECK(operation IN ('Inclusão','Alteração','Exclusão')), before_json TEXT, after_json TEXT)")
   c.execute('CREATE INDEX IF NOT EXISTS idx_audit_entity_record ON audit_events(entity,record_id,event_id)')
   c.execute('CREATE INDEX IF NOT EXISTS idx_audit_revision ON audit_events(revision)')
   c.execute('PRAGMA user_version=2')
  c.commit()
 except BaseException:
  c.rollback(); raise

def init():
 with LOCK:
  with connect() as c:
   version=c.execute('PRAGMA user_version').fetchone()[0]
   if version<SCHEMA_VERSION and c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='animals'").fetchone(): backup()
   migrate(c)

def read_state(c):
 d={k:[json.loads(r[0]) for r in c.execute('SELECT payload FROM '+k+' ORDER BY rowid')] for k in KEYS}
 histories={}
 for ferro,payload in c.execute('SELECT ferro,payload FROM status_history ORDER BY ferro,seq'):
  histories.setdefault(ferro,[]).append(json.loads(payload))
 for a in d['animals']: a['statusHistory']=histories.get(a['ferro'],[])
 meta=dict(c.execute("SELECT key,value FROM meta WHERE key IN ('config','revision')"))
 d['config']=json.loads(meta['config']); return d,int(meta['revision'])

def state():
 with connect() as c:
  c.execute('BEGIN')
  return read_state(c)

def audit_records(d):
 result={}
 for entity in KEYS:
  result[entity]={r['id']:{k:v for k,v in r.items() if k!='audit'} for r in d[entity]}
 cfg=d['config']; special=('farmRecords','locationRecords','costs','saleAllocations','domains','queries','defaultQueries','columnPrefs')
 for entity in special[:4]:
  result[entity]={str(r.get('id') or json.dumps([r.get('saleId'),r.get('animalId')],ensure_ascii=False)):r for r in cfg.get(entity,[])}
 for entity in special[4:]:
  result[entity]={str(k):v for k,v in cfg.get(entity,{}).items()}
 result['config']={k:v for k,v in cfg.items() if k not in special}
 return result

def audit_diff(c,old,new,revision,source):
 before,after=audit_records(old),audit_records(new)
 now=datetime.now(timezone.utc).isoformat()
 def encode(v): return json.dumps(v,ensure_ascii=False,sort_keys=True,allow_nan=False)
 rows=[]
 for entity in sorted(before.keys()|after.keys()):
  a,b=before.get(entity,{}),after.get(entity,{})
  for rid in sorted(a.keys()|b.keys()):
   if rid in a and rid in b and a[rid]==b[rid]: continue
   op='Inclusão' if rid not in a else 'Exclusão' if rid not in b else 'Alteração'
   rows.append((now,revision,source,entity,rid,op,encode(a[rid]) if rid in a else None,encode(b[rid]) if rid in b else None))
 c.executemany('INSERT INTO audit_events(recorded_at,revision,source,entity,record_id,operation,before_json,after_json) VALUES(?,?,?,?,?,?,?,?)',rows)

def audit_page(offset=0,search='',entity='',operation=''):
 offset=max(0,int(offset)); where=[]; args=[]
 if entity: where.append('entity=?'); args.append(entity)
 if operation: where.append('operation=?'); args.append(operation)
 if search:
  where.append("instr(lower(record_id || ' ' || coalesce(before_json,'') || ' ' || coalesce(after_json,'')),lower(?))>0"); args.append(search)
 clause=' WHERE '+' AND '.join(where) if where else ''
 with connect() as c:
  c.execute('BEGIN'); c.row_factory=sqlite3.Row
  total=c.execute('SELECT count(*) FROM audit_events'+clause,args).fetchone()[0]
  rows=[dict(r) for r in c.execute('SELECT * FROM audit_events'+clause+' ORDER BY event_id DESC LIMIT 25 OFFSET ?',(*args,offset))]
 return {'total':total,'rows':rows}

def backup():
 return snapshot(DB)

def valid_date(v):
 try: return datetime.strptime(v,'%Y-%m-%d').strftime('%Y-%m-%d')==v
 except (ValueError,TypeError): return False

def validate_changes(d, old, importing):
 # Existing historical records are not reinterpreted on ordinary edits.
 if type(importing) is not bool: raise ValueError('Modo de importação inválido')
 def changed(r,p,keys): return not p or any(r.get(k)!=p.get(k) for k in keys)
 def text(v): return isinstance(v,str) and bool(v.strip())
 def number(v):
  try: return not isinstance(v,bool) and math.isfinite(float(v))
  except (ValueError,TypeError,OverflowError): return False
 today=datetime.now().date().isoformat()
 cfg=d['config']; prevcfg=old['config']
 for k in ('days','target'):
  v=cfg.get(k)
  if v!=prevcfg.get(k) and (not number(v) or float(v)<=0 or (k=='days' and not float(v).is_integer())): raise ValueError('Parâmetro inválido: '+k)
 animals={a['ferro']:a for a in d['animals']}
 prior={a['id']:a for a in old['animals']}
 for a in d['animals']:
  p=prior.get(a['id'],{}) if not importing else {}
  if not text(a['ferro']) or a['ferro']!=a['ferro'].strip(): raise ValueError('Ferro inválido')
  h=a.get('statusHistory',[])
  if not isinstance(h,list) or any(not isinstance(x,dict) for x in h): raise ValueError('Histórico de status inválido')
  if not importing:
   for k in ('entry','birth'):
    v=a.get(k)
    if changed(a,p,(k,)) and v and (not valid_date(v) or v>today): raise ValueError('Data inválida: '+k)
   if changed(a,p,('entry','birth')) and a.get('entry') and a.get('birth') and a['birth']>a['entry']: raise ValueError('Nascimento posterior à entrada')
   for x in h[len(p.get('statusHistory',[])):]:
    v=x.get('date')
    if not valid_date(v) or v>today or (a.get('entry') and v<a['entry']): raise ValueError('Data efetiva do status inválida')
    if not text(x.get('reason')): raise ValueError('Informe o motivo do status')
    if x.get('to')=='Morto' and not text(x.get('cause')): raise ValueError('Informe a causa do óbito')
 for k in ('weights','moves'):
  previous={r['id']:r for r in old[k]}
  for r in d[k]:
   p=previous.get(r['id'],{})
   if importing: continue
   a=animals[r['ferro']]
   if changed(r,p,('date',)) and (r['date']>today or (a.get('entry') and r['date']<a['entry'])): raise ValueError('Data do registro fora do período do boi')
   if k=='weights':
    if changed(r,p,('height',)) and r.get('height') not in (None,'') and (not number(r['height']) or float(r['height'])<0): raise ValueError('Altura inválida')
   if k=='moves' and changed(r,p,('type','destination','pasture')):
    if not text(r.get('type')): raise ValueError('Informe o tipo da movimentação')
    if r['type'] in ('Transferência','Mudança de pasto') and not text(r.get('destination')): raise ValueError('Informe o destino da movimentação')
    if r['type']=='Transferência' and 'farmRecords' in cfg and not any(f.get('name')==r['destination'] and f.get('active') for f in cfg['farmRecords']): raise ValueError('Fazenda de destino inválida')
    if r['type']=='Transferência' and r.get('pasture') and 'locationRecords' in cfg and not any(l.get('name')==r['pasture'] and l.get('farm')==r['destination'] and l.get('active') for l in cfg['locationRecords']): raise ValueError('Pasto não pertence à fazenda de destino')
    if r['type']=='Mudança de pasto' and 'locationRecords' in cfg and not any(l.get('name')==r['destination'] and l.get('active') and (l.get('farm') or '')==(a.get('farm') or '') and (not r.get('pasture') or r['pasture']==l.get('name')) for l in cfg['locationRecords']): raise ValueError('Pasto de destino inválido')

def validate_duplicates(old,new):
 # Compare business keys, not generated IDs or free-text notes. Historical
 # duplicates can remain or be reduced, but their count cannot increase.
 from collections import Counter
 from decimal import Decimal
 import unicodedata
 def norm(v): return unicodedata.normalize('NFC',str(v or '')).strip().casefold()
 def key(k,r):
  if k=='animals': return (norm(r['ferro']),)
  if k=='weights': return (norm(r['ferro']),r['date'],Decimal(str(r['weight'])))
  return tuple(norm(r.get(f)) for f in ('ferro','date','type','origin','destination','pasture'))
 for k,label in (('animals','Ferro'),('weights','Pesagem'),('moves','Movimentação')):
  before=Counter(key(k,r) for r in old[k]); after=Counter(key(k,r) for r in new[k])
  for identity,count in after.items():
   if count>max(1,before[identity]):
    raise ValueError(label+' duplicada: '+ ' / '.join(map(str,identity)))

def write(d,rev,importing=False,source=None):
 with LOCK: return _write(d,rev,importing,source)

def _write(d,rev,importing=False,source=None):
 old,current=state()
 if rev!=current: raise ValueError('Base alterada em outra janela. Recarregue a página.')
 if not isinstance(d,dict) or type(rev) is not int or type(importing) is not bool: raise ValueError('Solicitação inválida')
 if not isinstance(d.get('config'),dict): raise ValueError('Configuração inválida')
 previous={a['id']:a for a in old['animals']}; ferros=set()
 for k in KEYS:
  if not isinstance(d.get(k),list): raise ValueError('Estrutura inválida: '+k)
  ids=set()
  for r in d[k]:
   if not isinstance(r,dict) or not re.fullmatch('[a-zA-Z0-9_-]+',str(r.get('id',''))) or not isinstance(r.get('id'),str) or r['id'] in ids: raise ValueError('ID inválido ou duplicado')
   ids.add(r['id'])
   if k=='animals':
    f=r.get('ferro'); s=r.get('status'); h=r.get('statusHistory',[])
    if not isinstance(f,str) or not f.strip() or f in ferros: raise ValueError('Ferro vazio ou duplicado')
    if not isinstance(h,list) or any(not isinstance(x,dict) for x in h): raise ValueError('Histórico inválido')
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
 # Preserve server-owned audit and validate new financial data before committing.
 if not importing:
  for a in d['animals']:
   p=previous.get(a['id'])
   audit=list(p.get('audit',[])) if p else []
   if p:
    for field in sorted(set(p)|set(a)):
     if field in ('audit','statusHistory','id'): continue
     if p.get(field)!=a.get(field):
      audit.append(dict(date=datetime.now(timezone.utc).isoformat(),field=field,before=p.get(field),after=a.get(field)))
   else: audit.append(dict(date=datetime.now(timezone.utc).isoformat(),field='Cadastro',before='',after=a['ferro']))
   a['audit']=audit
 c=d['config']; costs=c.get('costs',[])
 if not isinstance(costs,list): raise ValueError('Custos inválidos')
 animal_ids={a['id'] for a in d['animals']}; cost_ids=set()
 for r in costs:
  if not isinstance(r,dict) or r.get('animalId') not in animal_ids or not valid_date(r.get('date')) or type(r.get('cents')) is not int or r['cents']<0 or not r.get('id') or r['id'] in cost_ids: raise ValueError('Custo inválido ou sem boi')
  cost_ids.add(r['id'])
 # Explicit sale-lot allocations must never duplicate or change recorded revenue.
 allocations=c.get('saleAllocations',[])
 if not isinstance(allocations,list): raise ValueError('Rateios de receita inválidos')
 sale_by_id={r['id']:r for r in d['sales']}; seen=set(); groups={}
 for x in allocations:
  if not isinstance(x,dict) or x.get('animalId') not in animal_ids or x.get('saleId') not in sale_by_id or type(x.get('cents')) is not int or x['cents']<0: raise ValueError('Rateio de receita inválido')
  k=(x['saleId'],x['animalId'])
  if k in seen: raise ValueError('Boi duplicado no rateio de receita')
  seen.add(k); groups.setdefault(x['saleId'],[]).append(x)
 for sid,rows in groups.items():
  sale=sale_by_id[sid]; amount=float(sale.get('value') or 0); qty=float(sale.get('qty') or 0)
  if sale.get('ferro') or sum(x['cents'] for x in rows)!=int(amount*100+0.5) or qty>0 and qty!=len(rows): raise ValueError('Rateio incompatível com valor/quantidade da venda. Remova o rateio antes de alterar a venda.')
 for a in d['animals']:
  if a.get('purchaseValue') not in (None,''):
   v=float(a['purchaseValue'])
   if not 0<=v<1e12: raise ValueError('Valor de aquisição inválido')
  if a.get('estimateKgPrice') not in (None,'') and not 0<=float(a['estimateKgPrice'])<1e9: raise ValueError('Preço estimado inválido')
 if not importing:
  domains=c.get('domains',{}); farms=c.get('farmRecords',[]); locations=c.get('locationRecords',[])
  if not isinstance(domains,dict) or not isinstance(farms,list) or not isinstance(locations,list): raise ValueError('Cadastro auxiliar inválido')
  for k,rows in domains.items():
   if not isinstance(rows,list) or any(not isinstance(x,dict) or not isinstance(x.get('value'),str) or not x['value'].strip() or type(x.get('active')) is not bool for x in rows): raise ValueError('Domínio inválido: '+k)
   if len({x['value'].casefold() for x in rows})!=len(rows): raise ValueError('Valor duplicado no domínio '+k)
  if 'STATUSBOI' in domains and {x['value'] for x in domains['STATUSBOI'] if x['active']}!={'Vivo','Vendido','Abatido','Morto'}: raise ValueError('Domínio STATUSBOI protegido')
  farmnames=set(); locationnames=set()
  for x in farms:
   if not isinstance(x,dict) or not x.get('name') or x['name'] in farmnames or type(x.get('active')) is not bool: raise ValueError('Fazenda inválida ou duplicada')
   farmnames.add(x['name'])
  for x in locations:
   if not isinstance(x,dict) or not x.get('name') or x.get('farm') and x['farm'] not in farmnames or type(x.get('active')) is not bool: raise ValueError('Localização inválida')
   k=(x.get('farm',''),x['name'])
   if k in locationnames: raise ValueError('Localização duplicada na fazenda')
   locationnames.add(k)
  for x in locations:
   parent=x.get('parent'); visited={x['name']}
   while parent:
    if parent in visited: raise ValueError('Hierarquia circular de localizações')
    visited.add(parent); p=next((r for r in locations if r.get('farm','')==x.get('farm','') and r['name']==parent),None)
    if p is None: raise ValueError('Localização superior inválida')
    parent=p.get('parent')
  def active(k,v): return any(x.get('value')==v and x.get('active') is True for x in domains.get(k,[]))
  def check_domain(k,v,oldv):
   if v and v!=oldv and k in domains and not active(k,v): raise ValueError('Valor fora do domínio '+k+': '+str(v))
  for a in d['animals']:
   p=previous.get(a['id'],{})
   check_domain('RACABOI',a.get('breed'),p.get('breed')); check_domain('SEXO',a.get('sex'),p.get('sex'))
   if p.get('status')=='Vivo' and a['status']=='Morto' and 'MOTIVOOBITO' in domains:
    if not active('MOTIVOOBITO',a['statusHistory'][-1].get('cause')): raise ValueError('Causa do óbito fora do domínio')
   if a.get('farm') and a.get('farm')!=p.get('farm') and 'farmRecords' in c and not any(x.get('active') and x.get('name')==a['farm'] for x in farms): raise ValueError('Fazenda inválida')
   if a.get('pasture') and (a.get('farm'),a.get('pasture'))!=(p.get('farm'),p.get('pasture')) and 'locationRecords' in c and not any(x.get('active') and (x.get('farm') or '')==(a.get('farm') or '') and x.get('name')==a['pasture'] for x in locations): raise ValueError('Localização inválida para a fazenda')
  for k,dom in [('moves','TIPOMOVIMENTO'),('sales','TIPOVENDA')]:
   prev={r['id']:r for r in old[k]}
   for r in d[k]: check_domain(dom,r.get('type'),prev.get(r['id'],{}).get('type'))
  prevcost={r['id']:r for r in old['config'].get('costs',[])}
  for r in costs: check_domain('TIPOCUSTO',r.get('type'),prevcost.get(r['id'],{}).get('type'))
 if not importing:
  current_animals={a['id']:a for a in d['animals']}; old_ferro={a['ferro']:a['id'] for a in old['animals']}; new_ferro={a['ferro']:a['id'] for a in d['animals']}
  now=datetime.now(timezone.utc).isoformat()
  def describe(r,fields):
   if r is None: return ''
   return '; '.join(str(r.get(k,'')) for k in fields if r.get(k) not in (None,''))
  def log_related(before,after,fields,label,resolve):
   oldrows={r['id']:r for r in before}; newrows={r['id']:r for r in after}
   for rid in oldrows.keys()|newrows.keys():
    o=oldrows.get(rid); n=newrows.get(rid); oi=resolve(o,False) if o else None; ni=resolve(n,True) if n else None
    if o and n and oi==ni and all(o.get(k)==n.get(k) for k in fields): continue
    for aid in {oi,ni}-{None}:
     if aid not in current_animals: continue
     operation='Inclusão' if oi!=aid else 'Exclusão' if ni!=aid else 'Alteração'
     current_animals[aid]['audit'].append(dict(date=now,field=label+' · '+operation,before=describe(o,fields) if oi==aid else '',after=describe(n,fields) if ni==aid else ''))
  def resolve_ferro(r,new): return (new_ferro if new else old_ferro).get(r.get('ferro'))
  for k,fields,label in [('weights',('date','weight','height','farm','responsible','notes'),'Pesagem'),('moves',('date','type','origin','destination','pasture','reason','notes'),'Movimentação'),('sales',('date','type','lot','qty','value','notes'),'Venda/abate')]:
   log_related(old[k],d[k],fields,label,resolve_ferro)
  log_related(old['config'].get('costs',[]),costs,('date','type','cents','allocation','note'),'Custo (centavos)',lambda r,new:r.get('animalId'))
  log_related(old['config'].get('saleAllocations',[]),allocations,('saleId','cents','allocation'),'Rateio de receita (centavos)',lambda r,new:r.get('animalId'))
 if importing:
  for a in d['animals']:
   previous_a=previous.get(a['id'])
   incoming=a.get('audit',[])
   a['audit']=list(previous_a.get('audit',[])) if previous_a else ([x for x in incoming if isinstance(x,dict)] if isinstance(incoming,list) else [])
 validate_changes(d,old,importing)
 if source!='Restauração SQLite': validate_duplicates(old,d)
 backup() # snapshot anterior; inclusive antes de importações
 with connect() as c:
  c.execute('BEGIN IMMEDIATE')
  if int(c.execute("SELECT value FROM meta WHERE key='revision'").fetchone()[0])!=current: raise ValueError('Base alterada em outra janela.')
  audit_diff(c,old,d,current+1,source or ('Importação' if importing else 'Aplicativo'))
  for k in ('status_history','weights','moves','sales','animals'): c.execute('DELETE FROM '+k)
  c.executemany('INSERT INTO animals VALUES(?,?,?,?)',((a['id'],a['ferro'],a['status'],json.dumps({k:v for k,v in a.items() if k!='statusHistory'},ensure_ascii=False)) for a in d['animals']))
  c.executemany('INSERT INTO status_history VALUES(?,?,?)',((a['ferro'],i,json.dumps(h,ensure_ascii=False)) for a in d['animals'] for i,h in enumerate(a.get('statusHistory',[]))))
  for k in KEYS[1:]:
   c.executemany('INSERT INTO '+k+' VALUES(?,?,?,?)',((r['id'],r.get('ferro') or None,r['date'],json.dumps(r,ensure_ascii=False)) for r in d[k]))
  c.execute("UPDATE meta SET value=? WHERE key='config'",(json.dumps(d['config'],ensure_ascii=False),)); c.execute("UPDATE meta SET value=? WHERE key='revision'",(str(current+1),))
 if settings()['external_backup']:
  try: backup()
  except (OSError,ValueError,sqlite3.Error): pass
 return current+1

class Handler(BaseHTTPRequestHandler):
 def send(self,obj,code=200):
  b=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(code); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b)
 def allowed(self): return self.headers.get('Host')==f'127.0.0.1:{PORT}'
 def do_GET(self):
  if not self.allowed(): return self.send({'error':'Host inválido'},403)
  path=urlparse(self.path).path
  with LOCK:
   if path=='/api/update-info': return self.send({'version':VERSION,'history':update_history(),'settings':settings(),'external_status':external_status()})
   if path=='/api/state':
    d,r=state(); return self.send({'data':d,'revision':r,'token':TOKEN})
   if path=='/api/audit':
    from urllib.parse import parse_qs
    q=parse_qs(urlparse(self.path).query); get=lambda k,default='':q.get(k,[default])[0]
    try: return self.send(audit_page(get('offset','0'),get('search'),get('entity'),get('operation')))
    except (ValueError,TypeError): return self.send({'error':'Filtro inválido'},400)
   if path=='/api/backups': return self.send({'path':str(DATA),'files':[p.name for p in sorted(BACK.glob('*.sqlite3'),reverse=True)],'carbon':(ROOT/'vendor/carbon.css').exists()})
  if path.lstrip('/') in ASSET_NAMES and path.startswith('/assets/'):
   name=path[1:]; p=ROOT/name
   if name in EMBEDDED_ASSETS: data=EMBEDDED_ASSETS[name].encode('utf-8')
   elif p.is_file(): data=p.read_bytes()
   else: return self.send({'error':'Arquivo da interface ausente'},404)
   self.send_response(200); self.send_header('Cache-Control','no-store'); self.send_header('Content-Type','text/css; charset=utf-8' if name.endswith('.css') else 'application/javascript; charset=utf-8'); self.end_headers(); self.wfile.write(data); return
  if path=='/': p=ROOT/'index.html'
  elif path=='/vendor/carbon.css': p=ROOT/'vendor/carbon.css'
  elif path=='/vendor/xlsx.js': p=ROOT/'vendor/xlsx.js'
  else: return self.send({'error':'Não encontrado'},404)
  if not p.exists(): return self.send({'error':'Dependência não instalada'},404)
  self.send_response(200); self.send_header('Cache-Control','no-store'); self.send_header('Content-Type',{'html':'text/html; charset=utf-8','css':'text/css','js':'application/javascript'}[p.suffix[1:]]); self.end_headers(); self.wfile.write(p.read_bytes())
 def do_POST(self):
  if not self.allowed() or self.headers.get('X-BoviMax-Token')!=TOKEN: return self.send({'error':'Acesso negado'},403)
  try:
   length=int(self.headers.get('Content-Length','0'))
   if not 0<length<100_000_000: raise ValueError('Tamanho inválido')
   d=json.loads(self.rfile.read(length)); path=urlparse(self.path).path
   if path=='/api/check-update': return self.send(check_update())
   with LOCK:
    if (DATA/'update_request.json').exists(): return self.send({'error':'Sistema reiniciando para atualização'},503)
    if path=='/api/local-settings':
     value=str(d.get('external_backup','')).strip()
     if value: external_dir(value)
     atomic_json(DATA/'local_settings.json',{'auto_update':d.get('auto_update') is True,'external_backup':value,'external_retention':retention(d.get('external_retention',0))})
     if value: backup()
     return self.send({'ok':True,'external_status':external_status()})
    if path=='/api/install-update':
     atomic_json(DATA/'update_request.json',{'requested':datetime.now().isoformat()})
     return self.send({'ok':True})
    if path=='/api/state': return self.send({'revision':write(d['data'],d['revision'],d.get('importing',False))})
    if path=='/api/backup': return self.send({'file':backup()})
    if path in ('/api/restore','/api/verify-backup'):
     name=d['file']; p=BACK/name
     if p.name!=name or not re.fullmatch(r'bovimax-[0-9-]+\.sqlite3',name) or not p.is_file(): raise ValueError('Backup inválido')
     if p.is_symlink(): raise ValueError('Backup inválido')
     if path=='/api/verify-backup':
      validate_backup(p)
      return self.send({'ok':True,'message':'Integridade SQLite e referências verificadas.'})
     if d['revision']!=state()[1]: raise ValueError('Recarregue a página')
     validate_backup(p)
     with closing(sqlite3.connect(':memory:')) as src:
      with closing(open_readonly(p)) as disk: disk.backup(src)
      validate_connection(src)
      if src.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise ValueError('Backup corrompido')
      if src.execute('PRAGMA user_version').fetchone()[0]>SCHEMA_VERSION: raise ValueError('Backup de versão mais recente')
      if src.execute('PRAGMA foreign_key_check').fetchone(): raise ValueError('Backup com referências inválidas')
      restored,_=read_state(src)
      write(restored,state()[1],True,'Restauração SQLite')
     return self.send({'ok':True})
   return self.send({'error':'Não encontrado'},404)
  except Exception as e: return self.send({'error':str(e)},400)
if __name__=='__main__':
 init()
 if '--test' in sys.argv: print(state()); sys.exit()
 observe_version()
 with LOCK: backup()
 server=ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
 print('Controle de bois: http://127.0.0.1:8765 | Dados:',DATA,flush=True)
 if '--no-browser' not in sys.argv: threading.Timer(.5,lambda:webbrowser.open('http://127.0.0.1:8765')).start()
 server.serve_forever()
