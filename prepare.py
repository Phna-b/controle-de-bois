"""One-time online setup; runtime does not use external resources."""
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import urljoin
import re, base64, mimetypes
root=Path(__file__).resolve().parent/'vendor'; root.mkdir(exist_ok=True)
def fetch(url):
 print('Obtendo',url,flush=True)
 with urlopen(Request(url,headers={'User-Agent':'BoviMax setup'}),timeout=45) as r: return r.read()
url='https://unpkg.com/carbon-components@10.58.15/css/carbon-components.min.css'
css=fetch(url).decode()
# Resolve CSS resources at installation time, including fonts, not at runtime.
cache={}
def embed(m):
 v=m.group(1).strip(' \"\'')
 if v.startswith(('data:','#')): return m.group(0)
 u=urljoin(url,v)
 if u not in cache:
  raw=fetch(u); mime=mimetypes.guess_type(u.split('?')[0])[0] or 'application/octet-stream'; cache[u]='data:'+mime+';base64,'+base64.b64encode(raw).decode()
 return 'url("'+cache[u]+'")'
css=re.sub(r'url\(([^)]*)\)',embed,css)
(root/'carbon.css').write_text(css,encoding='utf-8')
(root/'CARBON-LICENSE.txt').write_bytes(fetch('https://unpkg.com/carbon-components@10.58.15/LICENSE'))
(root/'xlsx.js').write_bytes(fetch('https://cdn.sheetjs.com/xlsx-0.20.3/package/dist/xlsx.full.min.js'))
print('Dependências preparadas. Uso offline disponível.')
