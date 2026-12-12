from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import os,json,re
from updater import FILES, LEGACY_FILES, ASSET_FILES
version=json.loads(Path('version.json').read_text())['version']
if not re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)',version): raise SystemExit('Versão inválida em version.json: use X.Y.Z')
tag=os.getenv('RELEASE_TAG')
if not tag and os.getenv('GITHUB_REF_TYPE')=='tag': tag=os.getenv('GITHUB_REF_NAME')
if tag and tag!='v'+version: raise SystemExit('Tag diferente de version.json: esperada v'+version)
if os.getenv('GITHUB_ACTIONS')=='true' and not tag: raise SystemExit('RELEASE_TAG não definida')
for filename,files in [('controle-de-bois-modular-update.zip',FILES),('controle-de-bois-instalador.zip',FILES+('bootstrap.py','Instalar.cmd','Iniciar.cmd','Preparar_dependencias.cmd','README.txt'))]:
 with ZipFile(filename,'w',ZIP_DEFLATED) as z:
  for f in files: z.write(f,f)

# Compatibility with installed launchers through V2.4.8: exact legacy file list.
# The modular HTML loads the same separate HTTP assets from the embedded copy.
source=Path('server.py').read_text(encoding='utf-8')
assert source.count('EMBEDDED_ASSETS={}')==1
embedded={name:Path(name).read_text(encoding='utf-8') for name in ASSET_FILES}
with ZipFile('controle-de-bois-update.zip','w',ZIP_DEFLATED) as z:
 for f in LEGACY_FILES:
  if f=='server.py': z.writestr(f,source.replace('EMBEDDED_ASSETS={}', 'EMBEDDED_ASSETS='+repr(embedded),1))
  else: z.write(f,f)

# Manifest published alongside the immutable versioned package.
import hashlib
Path("update-manifest.json").write_text(json.dumps({"tag_name":"v"+version,"sha256":hashlib.sha256(Path("controle-de-bois-modular-update.zip").read_bytes()).hexdigest()},indent=2),encoding="utf-8")
