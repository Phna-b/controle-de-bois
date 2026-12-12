from pathlib import Path
import os,json,hashlib,sys
from cryptography.hazmat.primitives import serialization,hashes
from cryptography.hazmat.primitives.asymmetric import padding
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from updater import SIGNING_MODULUS, SIGNING_EXPONENT, verify_manifest, REPO
key=serialization.load_pem_private_key(os.environ['UPDATE_SIGNING_KEY'].encode(),password=None)
pub=key.public_key().public_numbers()
if SIGNING_MODULUS=='CONFIGURE_PUBLIC_KEY' or pub.n!=int(SIGNING_MODULUS,16) or pub.e!=SIGNING_EXPONENT: raise SystemExit('Secret não corresponde à chave pública do atualizador')
files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in map(Path,['controle-de-bois-update.zip','controle-de-bois-modular-update.zip','controle-de-bois-instalador.zip','release/controle-de-bois-setup.exe'])}
manifest={'format':1,'repository':REPO,'tag_name':'v'+json.loads(Path('version.json').read_text())['version'],'sha256':files['controle-de-bois-modular-update.zip'],'files':files}
raw=json.dumps(manifest,sort_keys=True,separators=(',',':')).encode(); sig=key.sign(raw,padding.PKCS1v15(),hashes.SHA256()); verify_manifest(raw,sig)
Path('update-manifest.json').write_bytes(raw); Path('update-manifest.sig').write_bytes(sig)
