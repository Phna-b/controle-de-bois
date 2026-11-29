from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import os,json,re
from updater import FILES
version=json.loads(Path('version.json').read_text())['version']
if not re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)',version): raise SystemExit('Versão inválida em version.json: use X.Y.Z')
tag=os.getenv('RELEASE_TAG')
if not tag and os.getenv('GITHUB_REF_TYPE')=='tag': tag=os.getenv('GITHUB_REF_NAME')
if tag and tag!='v'+version: raise SystemExit('Tag diferente de version.json: esperada v'+version)
if os.getenv('GITHUB_ACTIONS')=='true' and not tag: raise SystemExit('RELEASE_TAG não definida')
for filename,files in [('controle-de-bois-update.zip',FILES),('controle-de-bois-instalador.zip',FILES+('bootstrap.py','Instalar.cmd','Iniciar.cmd','Preparar_dependencias.cmd','README.txt'))]:
 with ZipFile(filename,'w',ZIP_DEFLATED) as z:
  for f in files: z.write(f,f)
