import sys,unittest
sys.path.insert(0,'D:/Apps/HorseRide/server')
from history_subtitle_alignment import align_subtitles
class Alignment(unittest.TestCase):
 def test_long_asr(self):
  t='Birinci cümle. İkinci cümle. Üçüncü cümle. Dördüncü cümle. Beşinci cümle.'
  r=align_subtitles(t,[{'start':0,'end':10,'text':t}],lambda s:s.lower(),10)
  self.assertEqual(r['minimumSimilarity'],1);self.assertTrue(all(len(x['text'].split())<=6 for x in r['subtitles']))
 def test_wrong_script(self):
  with self.assertRaises(ValueError):align_subtitles('Bir yarış kazandı. Sonra sinemaya gitti.',[{'start':0,'end':10,'text':'Tamamen başka ilgisiz bir haber.'}],lambda s:s.lower(),10)
 def test_overlap(self):
  with self.assertRaises(ValueError):align_subtitles('A. B.',[{'start':0,'end':4,'text':'A.'},{'start':2,'end':6,'text':'B.'}],lambda s:s.lower(),6)
if __name__=='__main__':unittest.main()
