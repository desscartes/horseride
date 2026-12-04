import importlib.util,sys,unittest
from pathlib import Path
sys.path.insert(0,'D:/Apps/HorseRide/server')
spec=importlib.util.spec_from_file_location('s','D:/Apps/HorseRide/server/local-speech-review.py');s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
class Numbers(unittest.TestCase):
 def test_thirteenth(self):self.assertEqual(s.norm('on üçüncü sıradaydı'),s.norm('13. sıradaydı'))
 def test_twentyfirst(self):self.assertEqual(s.norm('yirmi birinci'),s.norm('21.'))
 def test_half(self):self.assertEqual(s.norm('dört buçuk boy'),s.norm('4,5 boy'))
 def test_other_decimal(self):self.assertNotEqual(s.norm('4,6 boy'),s.norm('dört buçuk boy'))
 def test_wrong_ordinal(self):self.assertNotEqual(s.norm('on üçüncü'),s.norm('14.'))
 def test_date(self):self.assertNotEqual(s.norm('13.06.1931'),s.norm('13061931'))
 def test_group(self):self.assertNotEqual(s.norm('1.234,5'),s.norm('1234 buçuk'))
if __name__=='__main__':unittest.main()
