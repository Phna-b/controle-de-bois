from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import os,json
from updater import FILES,ver
version=json.loads(Path('version.json').read_text())['version']
if os.getenv('GITHUB_REF_NAME') and ver(os.environ['GITHUB_REF_NAME'])!=ver(version): raise SystemExit('Tag diferente de version.json')
for filename,files in [('controle-de-bois-update.zip',FILES),('controle-de-bois-instalador.zip',FILES+('bootstrap.py','Instalar.cmd','Iniciar.cmd','Preparar_dependencias.cmd','README.txt'))]:
 with ZipFile(filename,'w',ZIP_DEFLATED) as z:
  for f in files: z.write(f,f)
