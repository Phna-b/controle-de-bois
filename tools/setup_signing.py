"""Run ONCE on the owner's computer. Never commit the private key."""
from pathlib import Path
import re, os, base64
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
root=Path(__file__).resolve().parents[1]
path=Path.home()/'.controle-de-bois-signing.pem'
u=root/'updater.py'
s=u.read_text(encoding='utf-8')
if path.exists():
 key=serialization.load_pem_private_key(path.read_bytes(),password=None)
else:
 if 'SIGNING_MODULUS = "CONFIGURE_PUBLIC_KEY"' not in s: raise SystemExit('Chave já configurada; recupere a chave privada original.')
 key=rsa.generate_private_key(public_exponent=65537,key_size=3072)
 fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'wb') as f: f.write(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
n=format(key.public_key().public_numbers().n,'x')
old=re.search(r'SIGNING_MODULUS = "([^"]+)"',s).group(1)
if old not in ('CONFIGURE_PUBLIC_KEY',n): raise SystemExit('Chave existente diferente; não rotacione sem planejar a transição.')
u.write_text(s.replace('SIGNING_MODULUS = "'+old+'"','SIGNING_MODULUS = "'+n+'"',1),encoding='utf-8')
print('Chave pública configurada em updater.py. Chave privada em',path)
print('Copie o conteúdo PEM desse arquivo para o secret UPDATE_SIGNING_KEY no GitHub. Nunca faça commit dele.')
