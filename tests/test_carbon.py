import re, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class CarbonTests(unittest.TestCase):
 def test_classes_and_theme(self):
  sources='\n'.join(p.read_text(encoding='utf-8') for p in (ROOT/'assets').glob('*') if p.suffix in ('.js','.css'))
  self.assertNotIn('bx--',sources)
  for cls in ('cds--btn','cds--data-table','cds--text-input','cds--tile'):
   self.assertIn(cls,sources)
  for name in ('theme-init.js','shell.js'):
   self.assertIn('dataset.carbonTheme',(ROOT/'assets'/name).read_text(encoding='utf-8'))
 def test_pinned_distribution(self):
  self.assertIn('@carbon/styles@1.75.0/css/styles.min.css',(ROOT/'prepare.py').read_text(encoding='utf-8'))
  self.assertIn('/vendor/carbon.css',(ROOT/'index.html').read_text(encoding='utf-8'))
 def test_vendor_when_built(self):
  p=ROOT/'vendor/carbon.css'
  if not p.exists(): self.skipTest('Biblioteca ainda não preparada')
  css=p.read_text(encoding='utf-8')
  for cls in ('.cds--btn','.cds--data-table','.cds--text-input','.cds--tile'):
   self.assertIn(cls,css)
  for url in re.findall(r'url\(([^)]*)\)',css):
   self.assertTrue(url.strip(' \"\'').startswith(('data:','#')),url[:100])
