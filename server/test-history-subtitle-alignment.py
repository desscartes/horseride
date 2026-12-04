import unittest
from history_subtitle_alignment import align_subtitles
class SubtitleAlignmentTests(unittest.TestCase):
 def norm(self,t):return t.lower().replace('.','').replace(':','').strip()
 def test_sentence_times_preserved_and_names_not_replaced(self):
  text='Race begins. Named Horse wins.';rows=[{'start':0,'end':2,'text':'Race begins.'},{'start':3,'end':6,'text':'Named Horse wins.'}]
  r=align_subtitles(text,rows,self.norm,6)
  self.assertEqual(r['subtitles'][1]['start'],3);self.assertEqual(r['subtitles'][1]['text'],'Named Horse wins.')
 def test_split_asr_sentence_can_be_matched_without_rewriting_script(self):
  rows=[{'start':0,'end':1,'text':'One horse'},{'start':1,'end':3,'text':'wins this race.'}]
  r=align_subtitles('One horse wins this race.',rows,self.norm,3)
  self.assertEqual(r['subtitles'][0]['text'],'One horse wins this race.')
 def test_unrelated_or_invalid_timing_is_rejected(self):
  for rows in [[{'start':0,'end':2,'text':'Completely different topic'}],[{'start':0,'end':8,'text':'Named Horse wins.'}]]:
   with self.assertRaises(ValueError):align_subtitles('Named Horse wins.',rows,self.norm,3)
 def test_caption_word_limit(self):
  text='A horse and rider arrive at the racing stable.';r=align_subtitles(text,[{'start':0,'end':5,'text':text}],self.norm,5)
  self.assertTrue(all(len(s['text'].split())<=6 for s in r['subtitles']))
if __name__=='__main__':unittest.main()
