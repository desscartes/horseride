import unittest,importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('speech',Path(__file__).with_name('local-speech-review.py'));s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
class TurkishGroupingTests(unittest.TestCase):
 def test_grouped_thousands(self):self.assertEqual(s.norm('65.000 seyirci'),s.norm('altmış beş bin seyirci'))
 def test_wrong_number_still_rejected(self):self.assertTrue(s.compare('altmış beş bin seyirci','6.500 seyirci')['differences'])
 def test_year_sentence_not_merged(self):self.assertEqual(s.norm('1956. On dokuz'),['1956','19'])
 def test_short_decimal_not_joined(self):self.assertNotEqual(s.norm('3.5'),['35'])
 def test_date_not_joined(self):self.assertNotEqual(s.norm('13.06.1931'),['13061931'])
 def test_multi_group(self):self.assertEqual(s.norm('1.234.567'),['1234567'])
 def test_decimal_comma_not_joined(self):self.assertNotEqual(s.norm('1.234,56'),['123456'])
if __name__=='__main__':unittest.main()
