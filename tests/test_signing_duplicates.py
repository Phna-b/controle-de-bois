import unittest, copy, json
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
import updater, server

class SigningTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.key=rsa.generate_private_key(public_exponent=65537,key_size=3072)
 def test_signature_and_tampering(self):
  raw=b'{"test":1}'; sig=self.key.sign(raw,padding.PKCS1v15(),hashes.SHA256()); n=self.key.public_key().public_numbers().n
  updater.verify_manifest(raw,sig,n)
  for message,signature in ((raw+b' ',sig),(raw,sig[:-1]),(raw,bytes(len(sig)))):
   with self.assertRaises(ValueError): updater.verify_manifest(message,signature,n)
 def test_manifest_download_and_no_fallback(self):
  digest='a'*64; name='controle-de-bois-modular-update.zip'; raw=json.dumps(dict(format=1,repository=updater.REPO,tag_name='v2.5.9',sha256=digest,files={name:digest})).encode(); sig=self.key.sign(raw,padding.PKCS1v15(),hashes.SHA256())
  with patch.object(updater,'SIGNING_MODULUS',format(self.key.public_key().public_numbers().n,'x')),patch.object(updater,'get',side_effect=[raw,sig]) as get:
   self.assertEqual(updater.latest_release()['assets'][0]['digest'],'sha256:'+digest); self.assertEqual(get.call_count,2)
  with patch.object(updater,'SIGNING_MODULUS','CONFIGURE_PUBLIC_KEY'),patch.object(updater,'get') as get:
   with self.assertRaises(ValueError): updater.latest_release()
   get.assert_not_called()

class DuplicateTests(unittest.TestCase):
 def test_business_keys(self):
  empty=dict(animals=[],weights=[],moves=[])
  for k,row,duplicate in [('animals',dict(ferro='ABC'),dict(ferro='abc')),('weights',dict(ferro='001',date='2020-01-01',weight=200),dict(ferro='001',date='2020-01-01',weight='200.0')),('moves',dict(ferro='001',date='2020-01-01',type='Transferência',origin='A',destination='B'),dict(ferro='001',date='2020-01-01',type='transferência',origin='A',destination='B'))]:
   old=copy.deepcopy(empty); old[k]=[dict(row,id='1')]; new=copy.deepcopy(old); new[k].append(dict(duplicate,id='2'))
   with self.assertRaises(ValueError): server.validate_duplicates(old,new)
   server.validate_duplicates(new,new); server.validate_duplicates(new,old)
 def test_distinct_weighings(self):
  old=dict(animals=[],weights=[],moves=[]); new=copy.deepcopy(old); new['weights']=[dict(ferro='001',date='2020-01-01',weight=200),dict(ferro='001',date='2020-01-01',weight=201),dict(ferro='001',date='2020-01-02',weight=200)]; server.validate_duplicates(old,new)
