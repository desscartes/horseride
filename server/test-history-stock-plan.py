import datetime,unittest
from history_stock_plan import reserve_sources
class SourceReservations(unittest.TestCase):
 def p(self,id,hash=None,**extra):return {'id':id,'sourceReviewed':True,'series':'world','asset':{'sha256':hash or id},**extra}
 def test_overdue_preference_is_not_expired_and_never_double_books(self):
  rows=reserve_sources(datetime.date(2026,11,17),[self.p('a',preferredDay='2026-11-01')])
  self.assertEqual(rows[0]['package']['id'],'a');self.assertEqual(sum(bool(r['package']) for r in rows),1)
 def test_published_asset_cannot_be_rebranded(self):
  rows=reserve_sources(datetime.date(2026,11,17),[self.p('renamed',hash='used')],used_hashes={'used'})
  self.assertFalse(any(r['package'] for r in rows))
 def test_same_asset_cannot_reserve_two_days(self):
  rows=reserve_sources(datetime.date(2026,11,17),[self.p('a',hash='same'),self.p('b',hash='same')])
  self.assertEqual(sum(bool(r['package']) for r in rows),1)
 def test_friday_requires_next_gazi_and_other_days_world(self):
  world=self.p('world');gazi=self.p('gazi',series='gazi',asset={'year':1929,'sha256':'gazi'})
  rows=reserve_sources(datetime.date(2026,11,17),[world,gazi],next_gazi_year=1929)
  self.assertEqual(rows[2]['package']['id'],'gazi');self.assertEqual(rows[2]['requiredYear'],1929)
 def test_no_early_use_of_future_preference(self):
  rows=reserve_sources(datetime.date(2026,11,17),[self.p('later',preferredDay='2026-11-23')])
  self.assertEqual(next(r['day'] for r in rows if r['package']),'2026-11-23')
if __name__=='__main__':unittest.main()
