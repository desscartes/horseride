import unittest,importlib.util,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
spec=importlib.util.spec_from_file_location('final_agent',Path(__file__).with_name('history-final-review-agent.py'));a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
sys.path.insert(0,'D:/Apps/HorseRide/review-tools')
from PIL import Image,ImageDraw
class CaptionLayout(unittest.TestCase):
 def test_clear_band(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'card.png';Image.new('RGB',(720,1280),'#14262d').save(p);self.assertTrue(a.information_card_caption_band(p)['clear'])
 def test_footer_collision_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'card.png';im=Image.new('RGB',(720,1280),'#14262d');ImageDraw.Draw(im).rectangle((130,1090,580,1110),fill='white');im.save(p);self.assertFalse(a.information_card_caption_band(p)['clear'])
 def test_missing_asset_rejected(self):self.assertFalse(a.information_card_caption_band(Path('does-not-exist.png'))['clear'])
 def note(self,start,end,text):return ['0',start,end,'Note','','0','0','0','',text]
 def shots(self):return [{'start':0,'end':2,'label':'Gerçek dönem filmi'},{'start':2,'end':4,'label':'Özgün bilgi kartı'}]
 def test_source_notes_align(self):self.assertTrue(a.source_notes_match_shots([self.note('0:00:00.00','0:00:02.00','Gerçek dönem filmi'),self.note('0:00:02.00','0:00:04.00','Özgün bilgi kartı')],self.shots()))
 def test_blanket_archive_label_rejected(self):self.assertFalse(a.source_notes_match_shots([self.note('0:00:00.00','0:00:04.00','Gerçek dönem filmi')],self.shots()))
 def test_wrong_label_rejected(self):self.assertFalse(a.source_notes_match_shots([self.note('0:00:00.00','0:00:02.00','Arşiv')],[{'start':0,'end':2,'label':'Kart'}]))
 def test_wrong_time_rejected(self):self.assertFalse(a.source_notes_match_shots([self.note('0:00:00.00','0:00:03.00','Kart')],[{'start':0,'end':2,'label':'Kart'}]))
if __name__=='__main__':unittest.main()
