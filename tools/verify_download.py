"""Verify a downloaded installer or ZIP against the pinned public key."""
import hashlib,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from updater import verify_manifest,get,REPO
if len(sys.argv)!=3: raise SystemExit('Uso: python tools/verify_download.py v2.5.9 CAMINHO_DO_ARQUIVO')
tag=sys.argv[1]; path=Path(sys.argv[2])
if not re.fullmatch(r'v\d+\.\d+\.\d+',tag): raise SystemExit('Tag inválida')
base=f'https://github.com/{REPO}/releases/download/{tag}/'
raw=get(base+'update-manifest.json',64_000); verify_manifest(raw,get(base+'update-manifest.sig',1024)); m=json.loads(raw)
if m.get('format')!=1 or m.get('repository')!=REPO or m.get('tag_name')!=tag: raise SystemExit('Manifesto incompatível')
if m['files'].get(path.name)!=hashlib.sha256(path.read_bytes()).hexdigest(): raise SystemExit('Arquivo inválido ou nome diferente do publicado')
print('Assinatura e SHA-256 válidos:',path.name)
