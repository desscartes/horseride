import tempfile,pathlib,unittest,hashlib
from history_render_cache import fingerprint,reusable
class RenderResumeTests(unittest.TestCase):
 def test_changed_source_parameters_or_renderer_invalidate(self):
  a=fingerprint('source',['-ss',1],'code')
  for b in [fingerprint('new',['-ss',1],'code'),fingerprint('source',['-ss',2],'code'),fingerprint('source',['-ss',1],'new')]:self.assertNotEqual(a,b)
 def test_only_completed_unchanged_file_can_resume(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'clip.mp4';key=fingerprint('s',['a'],'r');p.write_bytes(b'completed')
   receipt={'fingerprint':key,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
   self.assertTrue(reusable(p,receipt,key));p.write_bytes(b'partial');self.assertFalse(reusable(p,receipt,key));p.unlink();self.assertFalse(reusable(p,receipt,key))
 def test_missing_receipt_is_never_approval(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'clip.mp4';p.write_bytes(b'video');self.assertFalse(reusable(p,None,'key'))
if __name__=='__main__':unittest.main()
