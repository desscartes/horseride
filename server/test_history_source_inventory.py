import unittest
from history_source_inventory import unique_unused_recipes
class InventoryTests(unittest.TestCase):
 def row(self,id,h,event=None):return {'episode':{'id':id},'package':{'eventKey':event or id,'asset':{'sha256':h}}}
 def test_voice_revisions_count_once(self):
  a=self.row('old','a','event');b=self.row('new','a','event');self.assertEqual(unique_unused_recipes([a,b],set(),set()),[b])
 def test_published_asset_excludes_new_id(self):self.assertEqual(unique_unused_recipes([self.row('new','a')],set(),{'a'}),[])
 def test_used_identity_is_excluded(self):self.assertEqual(unique_unused_recipes([self.row('used','a')],{'used'},set()),[])
 def test_distinct_films_remain(self):self.assertEqual(len(unique_unused_recipes([self.row('a','a'),self.row('b','b')],set(),set())),2)
class ReservationTests(unittest.TestCase):
 def test_explicit_preflight_revision_wins_without_reusing_assets(self):
  import datetime
  from history_stock_plan import reserve_sources
  def pack(id,d):return {'id':id,'directory':d,'sourceReviewed':True,'series':'world','asset':{'sha256':'same'},'preferredDay':'2026-12-03'}
  old,new=pack('old','old-dir'),pack('new','new-dir')
  rows=reserve_sources(datetime.date(2026,12,2),[old,new],preferences={'2026-12-03':'new-dir'})
  self.assertEqual(rows[0]['package']['id'],'new');self.assertTrue(all(x['package'] is None for x in rows[1:]))
 def test_preference_cannot_bypass_used_asset(self):
  import datetime
  from history_stock_plan import reserve_sources
  p={'id':'new','directory':'new','sourceReviewed':True,'series':'world','asset':{'sha256':'used'}}
  self.assertIsNone(reserve_sources(datetime.date(2026,12,2),[p],used_hashes={'used'},preferences={'2026-12-03':'new'})[0]['package'])
if __name__=='__main__':unittest.main()
