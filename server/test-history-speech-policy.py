import tempfile,pathlib,json,hashlib,unittest
from history_speech_policy import model_settings,verify_model_files,speech_checker_signature,TURBO_REPOSITORY,TURBO_REVISION,TURBO_MODEL_SHA
class SpeechPolicyTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.temp.name)
  for p in ['server','data/instagram','review-models/faster-whisper-large-v3-turbo']:(self.root/p).mkdir(parents=True,exist_ok=True)
  for f in ['local-speech-review.py','history_speech_policy.py']:(self.root/'server'/f).write_text('checker',encoding='utf-8')
  (self.root/'data/instagram/local-speech-policy.json').write_text(json.dumps({'model':'large-v3-turbo'}))
  self.manifest=self.root/'review-models/faster-whisper-large-v3-turbo/verified-local-model.json'
  self.manifest.write_text(json.dumps({'repository':TURBO_REPOSITORY,'revision':TURBO_REVISION,'sha256':{'model.bin':TURBO_MODEL_SHA}}))
 def tearDown(self):self.temp.cleanup()
 def test_pinned_model_metadata_required(self):
  self.assertEqual(model_settings(self.root)['key'],'large-v3-turbo')
  p=json.loads(self.manifest.read_text());p['revision']='unreviewed';self.manifest.write_text(json.dumps(p))
  with self.assertRaises(ValueError):model_settings(self.root)
 def test_policy_change_invalidates_checker_signature(self):
  old=speech_checker_signature(self.root)
  (self.root/'data/instagram/local-speech-policy.json').write_text(json.dumps({'model':'large-v3-turbo','revisionNote':'new policy'}))
  self.assertNotEqual(speech_checker_signature(self.root),old)
 def test_corrupt_data_never_passes_verification(self):
  path=self.root/'review-models/faster-whisper-large-v3-turbo/model.bin';path.write_bytes(b'wrong')
  with self.assertRaises(ValueError):verify_model_files(model_settings(self.root))
 def test_unknown_or_remote_model_is_rejected(self):
  (self.root/'data/instagram/local-speech-policy.json').write_text(json.dumps({'model':'https://example.com/model'}))
  with self.assertRaises(ValueError):model_settings(self.root)
if __name__=='__main__':unittest.main()
