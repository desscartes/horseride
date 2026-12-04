import unittest
from history_candidate_state import candidate_fingerprint,rejection_applies
class CandidateRepairTests(unittest.TestCase):
 def test_identical_failed_candidate_stays_held(self):
  key=candidate_fingerprint({'id':'a'},{'narration':'original'},'code')
  self.assertTrue(rejection_applies({'candidateFingerprint':key},key))
 def test_real_repair_invalidates_only_old_rejection(self):
  old=candidate_fingerprint({'id':'a'},{'pronunciations':{'name':'old'}},'code')
  new=candidate_fingerprint({'id':'a'},{'pronunciations':{'name':'fixed'}},'code')
  self.assertFalse(rejection_applies({'candidateFingerprint':old},new))
 def test_legacy_hold_is_not_silently_erased(self):
  self.assertTrue(rejection_applies({'type':'speech'},'unknown'))
 def test_voice_code_change_requires_new_review(self):
  self.assertNotEqual(candidate_fingerprint({}, {},'old'),candidate_fingerprint({}, {},'new'))
if __name__=='__main__':unittest.main()
