import sys,unittest,copy,tempfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from history_research import safe_url,publisher,validate_draft,validate_verdict,extract
from history_archive_media import get_metadata
from history_curation_proof import verify
class ResearchSafety(unittest.TestCase):
 def test_unapproved_hosts_and_credentials_rejected(self):
  for u in ['http://archive.org/metadata/a','https://archive.org.evil.com/x','https://x:secret@archive.org/x','https://127.0.0.1/x','https://archive.org:999/x']:
   with self.assertRaises(ValueError):safe_url(u)
 def test_same_publisher_mirrors_not_independent(self):
  self.assertEqual(publisher('https://gazi.tjk.org/x'),publisher('https://www.tjk.org/y'))
  self.assertEqual(publisher('https://collection.sciencemuseumgroup.org.uk/x'),publisher('https://blog.scienceandmediamuseum.org.uk/y'))
 def test_verifier_cannot_approve_missing_claim(self):
  d={'claims':[{'id':'a'},{'id':'b'}]};v={'approved':True,'interestScore':9,'naturalTurkishScore':9,'verdicts':[{'id':'a','supported':True}],'unsupportedSentences':[],'contradictions':[]}
  with self.assertRaises(ValueError):validate_verdict(d,v)
 def test_contradiction_is_hard_failure(self):
  d={'claims':[{'id':'a'}]};v={'approved':True,'interestScore':9,'naturalTurkishScore':9,'verdicts':[{'id':'a','supported':True}],'unsupportedSentences':[],'contradictions':['year mismatch']}
  with self.assertRaises(ValueError):validate_verdict(d,v)
 def test_low_interest_not_used_as_filler(self):
  d={'claims':[{'id':'a'}]};v={'approved':True,'interestScore':7,'naturalTurkishScore':9,'verdicts':[{'id':'a','supported':True}],'unsupportedSentences':[],'contradictions':[]}
  with self.assertRaises(ValueError):validate_verdict(d,v)
 def test_archive_rights_not_assumed_from_old_year(self):
  with tempfile.TemporaryDirectory() as x:
   p=Path(x);(p/'archive-metadata.json').write_text(json.dumps({'metadata':{'date':'1910','collection':['universal_newsreels']}}))
   with self.assertRaises(ValueError):get_metadata('historical-film',p)
 def test_foreign_collection_with_pd_tag_not_supported(self):
  with tempfile.TemporaryDirectory() as x:
   p=Path(x);(p/'archive-metadata.json').write_text(json.dumps({'metadata':{'collection':['uploads'],'licenseurl':'http://creativecommons.org/licenses/publicdomain/'}}))
   with self.assertRaises(ValueError):get_metadata('historical-film',p)
 def test_missing_proof_never_approved_by_boolean(self):
  with tempfile.TemporaryDirectory() as x:
   with self.assertRaises(ValueError):verify(Path(x),{'directory':'history-bank-test','sourceReviewed':True})
class SourceDateAndQuoteChecks(unittest.TestCase):
 def test_pdf_excerpt_does_not_mix_other_race_years(self):
  sys.path.insert(0,'D:/Apps/HorseRide/review-tools');import pymupdf
  doc=pymupdf.open();doc.new_page().insert_text((40,50),'May 4, 1940. GALLAHADION BIMELECH. Derby 1956 cross-reference.')
  doc.new_page().insert_text((40,50),'May 5, 1956. NEEDLES. This is the actual target Derby.')
  text=extract(doc.tobytes(),['1956','Derby'],Path('D:/Apps/HorseRide'))
  self.assertIn('NEEDLES',text);self.assertNotIn('GALLAHADION',text)
 def fixture(self):
  text="Churchill Downs'ta bin dokuz yüz kırk altı yılında Assault yarışa çıktı. Warren Mehrtens onun jokeyiydi. Koşudan önceki sonuçla o günkü sonuç arasında büyük bir fark vardı. Yarışın belirleyici bölümünde beklenmedik bir değişim yaşandı. Finişteki fark bu karşıtlığı daha da belirgin kıldı. Bu olay yalnızca bir kazanan adından ibaret değildi. Kaynaklar atın ve jokeyin hikayesini birlikte anlatıyor. Koşunun tarihi kaydı bu ayrıntıları koruyor. Dönemin yarışını anlamak için bu somut karşılaştırma önem taşıyor. Anlatımda yer alan adlar belgelerde açıkça bulunuyor."
  claims=[{'id':str(i),'fact':'Documented historical claim '+str(i),'evidence':[{'sourceId':j,'quote':'Assault won the Kentucky Derby'} for j in (0,1)]} for i in range(3)]
  d={'title':'Assault','year':1946,'dateSpoken':'bin dokuz yüz kırk altı','venue':'Churchill Downs','narration':text,'protagonists':['Assault','Warren Mehrtens'],'pronunciations':{'Assault':'Asolt','Warren Mehrtens':'Vorın Mertınz'},'claims':claims,'sceneLabels':['Sahne '+str(i) for i in range(8)],'beats':{k:{'excerpt':v,'claimIds':['0']} for k,v in zip(['hook','conflict','turningPoint','outcome'],["Assault yarışa çıktı",'Koşudan önceki sonuçla','beklenmedik bir değişim yaşandı','Finişteki fark'])}}
  sources=[{'id':i,'publisher':str(i)+'.org','text':'Assault won the Kentucky Derby.'} for i in (0,1)]
  return {'year':1946},d,sources
 def test_fabricated_quote_is_rejected_even_if_model_marks_verified(self):
  t,d,s=self.fixture();d['claims'][0]['evidence'][0]['quote']='A completely fabricated historical quotation'
  with self.assertRaisesRegex(ValueError,'Fabricated'):validate_draft(t,d,s)
 def test_two_links_same_publisher_cannot_corroborate_claim(self):
  t,d,s=self.fixture();s[1]['publisher']=s[0]['publisher']
  with self.assertRaisesRegex(ValueError,'independent'):validate_draft(t,d,s)
if __name__=='__main__':unittest.main()
