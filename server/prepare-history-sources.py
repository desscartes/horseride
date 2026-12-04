"""Restart-safe bounded source replenishment, invoked before each night/daily production.
Rehydrates vetted sources and exposes unresolved discovery/rights gaps; never fabricates review.
"""
from pathlib import Path
import os,json,datetime,time,msvcrt,importlib.util
from history_source_materializer import read,atomic,materialize,discover
from history_source_inventory import unique_unused_recipes
APP=Path(os.environ.get('HORSERIDE_APP_ROOT','D:/Apps/HorseRide'));ROOT=APP/'data/instagram';MAINT=APP/'data/maintenance'
def main(force=False):
 now=time.time();report=read(MAINT/'history-source-preparation.json')
 if not force and now-report.get('lastAttemptUnix',0)<300:return report
 used=set();used_hashes=set()
 for f in ROOT.glob('*/publication.json'):
  if read(f).get('status') in ('published_verified','published','removed_by_user_request'):
   used.add(read(f.parent/'manifest.json').get('episodeId'))
   used_hashes.update(a.get('sha256') for a in read(f.parent/'context-manifest.json').get('assets',{}).values() if a.get('sha256'))
 rows=[];recipes=read(ROOT/'history-source-recipes.json').get('recipes',[])
 for r in unique_unused_recipes(recipes,used,used_hashes):
  if r.get('episode',{}).get('id') in used:continue
  try:
   pack=materialize(APP,r)
   spec=importlib.util.spec_from_file_location('source_story_review',APP/'server/history-story-review.py');review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review)
   assessment=review.assess(read(ROOT/pack['directory']/'episode.json'),pack)
   rows.append({'id':pack['id'],'status':'source_ready' if assessment['status']=='story_rules_passed' else 'editorial_revision_required','reasons':assessment['reasons']})
  except Exception as e:rows.append({'id':r.get('episode',{}).get('id'),'status':'source_revision_required','reason':str(e)[:220]})
 discovery=read(MAINT/'history-source-discovery.json');discovered=None
 try:
  if not discovery.get('checkedAt') or (datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(discovery['checkedAt'])).total_seconds()>21600:discovered=discover(APP)
 except Exception as e:rows.append({'id':'discovery','status':'network_retry_pending','reason':str(e)[:180]})
 ready=sum(r['status']=='source_ready' for r in rows)
 report={'checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'lastAttemptUnix':now,'status':'sources_materialized' if ready else 'source_attention_required','readySources':ready,'weeklyTarget':7,'missingToTarget':max(0,7-ready),'rows':rows,'discoveredCandidates':discovered,'codexRequired':False,'canPublish':False,'qualityBypass':False}
 atomic(MAINT/'history-source-preparation.json',report);return report
if __name__=='__main__':
 import sys
 MAINT.mkdir(parents=True,exist_ok=True);lock=open(MAINT/'history-source-preparation.lock','a+b');lock.write(b'0');lock.flush();lock.seek(0)
 try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
 except OSError:raise SystemExit(0)
 try:print(json.dumps(main('--force' in sys.argv),ensure_ascii=False))
 finally:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1);lock.close()
