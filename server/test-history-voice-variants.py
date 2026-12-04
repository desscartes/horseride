import unittest
from history_voice_variants import select_variant,failed_variant
class VoiceVariantsTests(unittest.TestCase):
 def ep(self):return {'narration':'Named story','pronunciations':{'Phalanx':'Falanks'},'nameRatePercent':0}
 def variants(self):return [{'label':'natural','nameRatePercent':0},{'label':'clear','nameRatePercent':-5,'pronunciationIpa':{}}]
 def test_failure_waits_then_uses_only_next_curated_direction(self):
  ep,state,reason=select_variant(self.ep(),self.variants(),{},'code',0);self.assertIsNone(reason)
  state=failed_variant(state,'voice','checker',{'differences':['name']},0)
  self.assertEqual(select_variant(self.ep(),self.variants(),state,'code',100)[2],'waiting_for_voice_retry_cooldown')
  ep,state,reason=select_variant(self.ep(),self.variants(),state,'code',181);self.assertIsNone(reason);self.assertEqual(ep['nameRatePercent'],-5)
  state=failed_variant(state,'voice2','checker',{},181)
  self.assertEqual(select_variant(self.ep(),self.variants(),state,'code',500)[2],'curated_voice_directions_exhausted')
 def test_new_reviewed_direction_set_requires_new_hash(self):
  ep,state,_=select_variant(self.ep(),self.variants(),{},'old',0);state=failed_variant(state,'v','c',{},0)
  self.assertEqual(select_variant(self.ep(),self.variants(),state,'new',1)[1]['index'],0)
 def test_cannot_change_narration_or_delete_names(self):
  for variants in [[{'narration':'edited'}],[{'pronunciations':{'Unknown':'name'}}]]:
   with self.assertRaises(ValueError):select_variant(self.ep(),variants,{},'c',0)
 def test_attempts_are_limited_to_three_and_rate_is_bounded(self):
  for variants in [[{}]*4,[{'nameRatePercent':99}]]:
   with self.assertRaises(ValueError):select_variant(self.ep(),variants,{},'c',0)
if __name__=='__main__':unittest.main()
