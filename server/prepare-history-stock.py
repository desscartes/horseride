"""Local rolling seven-day preflight. It cannot publish or invent source packages."""
from pathlib import Path
import json,datetime,subprocess,os,msvcrt,hashlib,importlib.util,sys
from history_stock_plan import reserve_sources,asset_hashes
from history_ready_reservation import reserve as reserve_ready
APP=Path('D:/Apps/HorseRide');ROOT=APP/'data/instagram';MAINT=APP/'data/maintenance';PY=APP/'.venv/Scripts/python.exe'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else {}
def write(p,v):
 temp=p.with_name(p.name+f'.{os.getpid()}.tmp');temp.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8');temp.replace(p)
def main():
 spec=importlib.util.spec_from_file_location('story_review',APP/'server/history-story-review.py');reviewer=importlib.util.module_from_spec(spec);spec.loader.exec_module(reviewer)
 today=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).date();rows=[];pending=[]
 packs=[read(f) for f in ROOT.glob('history-*/story-package.json')]
 used=set();used_hashes=set()
 for f in ROOT.glob('*/publication.json'):
  if read(f).get('status')=='published_verified':
   used.add(read(f.parent/'manifest.json').get('episodeId'))
   used_hashes.update(a.get('sha256') for a in read(f.parent/'context-manifest.json').get('assets',{}).values() if a.get('sha256'))
 # Do not reserve today's selected unpublished episode again for a future day.
 current=read(ROOT/'history-days'/(today.isoformat()+'-autonomous.json'))
 current_package=next((p for p in packs if p.get('directory')==current.get('packageDirectory')),None)
 if current_package:
  used.add(current_package['id']);used_hashes.update(asset_hashes(current_package))
 series=read(ROOT/'gazi-series/ledger.json');year=max([e['year'] for e in series.get('episodes',[]) if e.get('status')=='published_verified'] or [1926])+1
 eligible=[];editorial_rejections=[]
 for p in packs:
  episode=read(ROOT/p['directory']/'episode.json')
  checks=[reviewer.assess({**episode,'narration':v},p) for v in p.get('narrationVariants',[episode.get('narration','')])]
  if any(r['status']=='story_rules_passed' for r in checks):eligible.append(p)
  elif p.get('id') not in used:editorial_rejections.append({'package':p['directory'],'status':'story_revision_required','reasons':checks[0]['reasons'] if checks else ['No narration']})
 preferences={f.stem.removesuffix('-autonomous'):read(f).get('packageDirectory') for f in (ROOT/'history-preflight-days').glob('*-autonomous.json')}
 reservations=reserve_sources(today,eligible,used,used_hashes,year,preferences=preferences,horizon=14)
 for reserved in reservations:
  day=reserved['day'];p=reserved['package']
  if not p and reserved['series']=='gazi':
   gazi=ROOT/f'history-daily-{day}-gazi-{reserved["requiredYear"]}-narrated-documents'
   if (gazi/'final-quality-approval.json').exists():
    result=subprocess.run(['D:/Tools/node-v24.15.0-win-x64/node.exe',str(APP/'server/history-final-quality.mjs'),str(gazi)],cwd=APP,capture_output=True,text=True,timeout=40,creationflags=subprocess.CREATE_NO_WINDOW)
    try:quality=json.loads(result.stdout)
    except (ValueError,TypeError):quality={}
    voice=read(gazi/'voice-source.json').get('voice',{});release=read(gazi/'release-schedule.json');ep=read(gazi/'episode.json');queue=read(ROOT/'gazi-documentary-queue.json');queue=next((x for x in queue.get('items',[queue]) if x.get('day')==day),{})
    expected='tr-TR-AhmetNeural' if (datetime.date.fromisoformat(day)-datetime.date(2026,11,3)).days%2==0 else 'tr-TR-EmelNeural'
    scheduled=release.get('day')==day and release.get('publicationId')==gazi.name and release.get('notBefore')==day+'T10:00:00+03:00'
    if quality.get('approved') is True and voice.get('day')==day and voice.get('voice')==expected and ep.get('year')==reserved['requiredYear'] and scheduled and queue.get('publicationId')==gazi.name and queue.get('day')==day and queue.get('year')==reserved['requiredYear']:
     rows.append({'day':day,'status':'preflight_passed','directory':gazi.name,'series':'gazi','presentationProfile':'verified_gazi_documents','requiredYear':reserved['requiredYear'],'proof':'Exact approved media, source hashes, chronological year, native daily voice and scheduled local Gazi dispatcher; not a generic source-bank placeholder.'});continue
  if not p:rows.append({'day':day,'status':'source_package_missing','series':reserved['series'],'requiredYear':reserved['requiredYear']});continue
  fingerprint=hashlib.sha256(json.dumps(p,sort_keys=True,ensure_ascii=False).encode()+b''.join((APP/'server'/n).read_bytes() for n in ['history-story-review.py','local-speech-review.py','local-video-review.py','history-final-review-agent.py','history-final-quality.mjs','history-production-controller.py','daily-history-engine.py','history-motion-native.py','history_render_cache.py'])).hexdigest();receipt=read(MAINT/('daily-history-preflight-'+day+'.json'))
  episode=read(ROOT/p['directory']/'episode.json')
  editorial=[reviewer.assess({**episode,'narration':v},p) for v in p.get('narrationVariants',[episode.get('narration','')])]
  if not any(r['status']=='story_rules_passed' for r in editorial):
   rows.append({'day':day,'package':p['directory'],'status':'story_revision_required','reason':editorial[0]['reasons']});continue
  marker=MAINT/('history-stock-attempt-'+day+'.json')
  stamp=read(marker);same=stamp.get('packageSha256')==fingerprint
  # Adopt already-produced media only after the exact current final-quality gate,
  # dated preflight receipt and reservation all pass. A stale stamp is not proof.
  matched=Path(receipt.get('directory','')).name==f"history-daily-{day}-{p['id']}"
  if matched and receipt.get('status')=='preflight_passed' and (not same or not stamp.get('completed')) and reserve_ready(day,p['directory']):
   stamp={'packageSha256':fingerprint,'completed':True,'status':'preflight_passed','proof':'Exact current media quality gate and dated reservation passed','checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()}
   write(marker,stamp);same=True
  status=receipt.get('status') if same else 'preparation_pending'
  if not same or not stamp.get('completed'):pending.append((day,p,fingerprint))
  rows.append({'day':day,'package':p['directory'],'status':status,'programRelevanceRecheckedOnPublicationDay':True})
 report={'checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'days':rows,'codexRequired':False,'canPublish':False,'sourcesAreCurated':True,'editorialRejections':editorial_rejections,'missingSourceDays':[r['day'] for r in rows if r['status']=='source_package_missing']}
 write(MAINT/'history-rolling-stock.json',report)
 if not pending or '--plan-only' in sys.argv:return
 day,p,fingerprint=pending[0];marker=MAINT/('history-stock-attempt-'+day+'.json');write(marker,{'packageSha256':fingerprint,'completed':False})
 with (MAINT/'history-rolling-stock.log').open('a',encoding='utf-8') as log:
  result=subprocess.run([str(PY),'-u',str(APP/'server/daily-history-engine.py'),'--prepare-day',day,'--prepare-package',p['directory']],cwd=APP,stdout=log,stderr=log,timeout=3600,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
 receipt=read(MAINT/('daily-history-preflight-'+day+'.json'))
 matched=Path(receipt.get('directory','')).name==f"history-daily-{day}-{p['id']}"
 terminal=matched and receipt.get('status') in ['preflight_passed','preflight_revision_required','quality_revision_required','story_revision_required']
 if matched and receipt.get('status')=='preflight_passed':terminal=reserve_ready(day,p['directory'])
 write(marker,{'packageSha256':fingerprint,'completed':terminal,'exitCode':result.returncode,'status':receipt.get('status'),'checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()})
 for r in rows:
  if r['day']==day:r['status']=receipt.get('status','failed')
 write(MAINT/'history-rolling-stock.json',report)
if __name__=='__main__':
 if '--plan-only' in sys.argv:
  main();raise SystemExit(0)
 lock=open(MAINT/'history-rolling-stock.lock','a+b');lock.write(b'0');lock.flush();lock.seek(0)
 try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
 except OSError as e:
  write(MAINT/'history-stock-worker-attempt.json',{'status':'worker_lock_unavailable','checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'errno':e.errno,'winerror':getattr(e,'winerror',None),'ready':False,'reason':'Existing worker lock could not be acquired; not equivalent to a completed stock preflight'})
  raise SystemExit(3)
 try:main()
 finally:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1);lock.close()
