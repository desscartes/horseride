from pathlib import Path
import tempfile,unittest,hashlib
from history_source_materializer import materialize,recipe_valid,safe_url,read
class SourceTests(unittest.TestCase):
 def make(self,root):
  h=hashlib.sha256(b'evidence').hexdigest();v=hashlib.sha256(b'film').hexdigest()
  return {'directory':'history-bank-test','reviewStatus':'facts_rights_cuts_reviewed','episode':{'id':'test'},'package':{'id':'test','directory':'history-bank-test','asset':{'file':'clip.mp4','sha256':v}},'evidence':[{'url':'https://archive.org/metadata/test','sha256':h}],'files':[{'file':'clip.mp4','url':'https://archive.org/download/test/clip.mp4','sha256':v}]}
 def fetch(self,url,path,**kw):
  path.write_bytes(b'evidence' if 'metadata' in url else b'film');return hashlib.sha256(path.read_bytes()).hexdigest()
 def test_unreviewed_discovery_cannot_be_promoted(self):
  with tempfile.TemporaryDirectory() as t:
   r=self.make(Path(t));r['reviewStatus']='discovered';self.assertFalse(recipe_valid(r))
   with self.assertRaises(ValueError):materialize(Path(t),r,downloader=self.fetch)
 def test_changed_source_never_creates_approved_package(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);r=self.make(root);r['evidence'][0]['sha256']='0'*64
   with self.assertRaises(ValueError):materialize(root,r,downloader=self.fetch)
   self.assertFalse((root/'data/instagram/history-bank-test/story-package.json').exists())
 def test_restart_reuses_exact_assets_and_does_not_fetch_again(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);r=self.make(root);materialize(root,r,downloader=self.fetch)
   def forbidden(*a,**kw):raise AssertionError('Repeated download')
   self.assertEqual(materialize(root,r,downloader=forbidden)['id'],'test')
 def test_asset_mismatch_fails_closed(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);r=self.make(root);r['files'][0]['sha256']='f'*64
   with self.assertRaises(ValueError):materialize(root,r,downloader=self.fetch)
 def test_network_and_path_scope(self):
  for url in ['http://archive.org/a','https://127.0.0.1/a','https://archive.org.evil.test/a','https://user:pass@archive.org/a']:
   with self.assertRaises(ValueError):safe_url(url)
 def test_changed_recipe_cannot_overwrite_review(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);r=self.make(root);materialize(root,r,downloader=self.fetch);r['episode']['title']='changed'
   with self.assertRaises(ValueError):materialize(root,r,downloader=self.fetch)
if __name__=='__main__':unittest.main()
