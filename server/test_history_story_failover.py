import unittest
from history_story_failover import reject_selection
class Failover(unittest.TestCase):
 def test_preserves_old_rejections_and_releases_only_current_selection(self):
  s={'day':'2026-11-26','packageDirectory':'history-bank-a','episodeId':'a','rejectedCandidates':{'b':{'type':'speech'}}}
  r=reject_selection(s,day=s['day'],directory=s['packageDirectory'],episode_id='a',fingerprint='hash',reason={'type':'voice'})
  self.assertEqual(set(r['rejectedCandidates']),{'a','b'});self.assertNotIn('packageDirectory',r);self.assertEqual(r['rejectedCandidates']['a']['candidateFingerprint'],'hash');self.assertEqual(s['episodeId'],'a')
 def test_stale_worker_cannot_discard_newer_selection(self):
  s={'day':'2026-11-26','packageDirectory':'history-bank-new','episodeId':'new'}
  self.assertIsNone(reject_selection(s,day=s['day'],directory='history-bank-old',episode_id='old',fingerprint='h',reason={}))
if __name__=='__main__':unittest.main()
