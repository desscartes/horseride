"""Autonomous local two-pass reporting with exact evidence, bounded attempts and checkpoints."""
from pathlib import Path
import datetime,hashlib,json,os,sys,re,shutil,time
from history_research import read,atomic,sha,evidence_sources,prompt_sources,local_model,validate_draft,validate_verdict,WRITE,VERIFY,folded
APP=Path(os.environ.get('HORSERIDE_APP_ROOT','D:/Apps/HorseRide'));ROOT=APP/'data/instagram';MAINT=APP/'data/maintenance';VERSION='local-evidence-editor-v1'
def focus(text,anchors):
 positions=[];t=folded(text)
 for a in anchors:
  # Text positions use original string to preserve exact quotations.
  for m in list(re.finditer(re.escape(a),text,re.I))[:4]:positions.append(max(0,m.start()-450))
 if not positions:return text[:5000]
 ranges=[]
 for p in sorted(set(positions)):
  if ranges and p<ranges[-1][1]:ranges[-1]=(ranges[-1][0],max(ranges[-1][1],p+1800))
  else:ranges.append((p,p+1800))
 return '\n[...passage break...]\n'.join(text[a:b] for a,b in ranges)[:6000]
def used_events(root):
 used=set()
 for f in (root/'data/instagram').glob('*/publication.json'):
  p=read(f)
  if p.get('status') not in ('published_verified','published','removed_by_user_request'):continue
  m=read(f.parent/'manifest.json');used.add(m.get('episodeId'))
  key=re.match(r'(kentucky|santa-anita)-(\d{4})',m.get('episodeId') or '')
  if key:used.add(key.group(0))
  if m.get('eventKey'):used.add(m['eventKey'])
 return used
def make_recipe(topic,draft,verdict,sources,folder):
 from history_archive_media import get_metadata
 media=read(folder/'archive-scene-review.json');acq=read(folder/'archive-acquisition.json')
 if media.get('status')!='scene_rules_passed' or media.get('sourceSha256')!=sha(folder/'archive.mp4'):raise ValueError('Fresh archive event/scene proof required')
 id=topic['id'];directory='history-bank-'+id;target=ROOT/directory;target.mkdir(exist_ok=True)
 episode={'id':id,'title':draft['title'],'series':topic.get('series','world'),'country':topic['country'],'year':topic['year'],'place':draft['venue'],'reviewed':True,'reviewScope':'Automatic exact-evidence editorial passes, archive licence/checksum, English transcript event anchors and local scene-exclusion checks. Models can err; not human historical/aesthetic approval.','narration':draft['narration'],'pronunciations':draft['pronunciations'],'nameRatePercent':0,'sources':list(dict.fromkeys([s['url'] for s in sources]+['https://archive.org/details/'+topic['archiveId']])),'tags':list(dict.fromkeys(['#YarışTarihi','#Atçılık','#'+re.sub(r'[^\w]','',draft['venue']),*topic.get('tags',[])]))}
 claims=[{'id':c['id'],'fact':c['fact'],'verified':True,'sourceUrls':list(dict.fromkeys(sources[e['sourceId']]['url'] for e in c['evidence'])),'attributed':c.get('attributed',False),'attribution':c.get('attribution')} for c in draft['claims']]
 contract={'version':'specific-reported-story-v1','venue':{'name':draft['venue']},'dateSpoken':draft['dateSpoken'],'protagonists':[{'name':n} for n in draft['protagonists']],**draft['beats'],'distinctiveDetail':draft['beats']['turningPoint'],'claims':claims,'publishedCoverage':[{'url':s['url'],'kind':'institutional_history','reviewed':True,'reportedFact':next((c['fact'] for c in claims if s['url'] in c['sourceUrls']),topic['title'])} for s in sources]}
 proof={'version':VERSION,'status':'cross_checked','generatedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'topicId':id,'eventKey':topic.get('eventKey',id),'writer':{'model':'qwen3:4b-instruct','local':True},'independentVerifier':verdict,'sources':[{'url':s['url'],'sha256':s['sha256'],'textSha256':s['textSha256'],'publisher':s['publisher']} for s in sources],'draftSha256':hashlib.sha256(json.dumps(draft,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),'narrationSha256':hashlib.sha256(episode['narration'].encode()).hexdigest(),'archiveSceneReviewSha256':sha(folder/'archive-scene-review.json'),'archiveAcquisitionSha256':sha(folder/'archive-acquisition.json'),'sourceSha256':acq['sha256'],'automatic':True,'limitations':'A separate local-model pass is not an independent human historian. Pixel classification excludes unrelated scene classes but does not establish historical identity. Final Turkish audio/video gates remain mandatory.'}
 proof['draftFileSha256']=sha(folder/'draft.json');proof['verifierFileSha256']=sha(folder/'verifier.json');proof['checkerSha256']=sha(APP/'server/history_archive_media.py');proof['researchCheckerSha256']=sha(APP/'server/history_research.py')
 atomic(target/'curation-report.json',proof)
 for name in ['draft.json','verifier.json','archive.mp4','archive-metadata.json','archive-acquisition.json','archive-transcript.json','range-model-review.json','archive-scene-review.json']:
  shutil.copy2(folder/name,target/name)
 if (folder/'cut-scene-reviews').exists():shutil.copytree(folder/'cut-scene-reviews',target/'cut-scene-reviews',dirs_exist_ok=True)
 if (folder/'rights-authority.html').exists():shutil.copy2(folder/'rights-authority.html',target/'rights-authority.html')
 asset={'file':'archive.mp4','sha256':acq['sha256'],'place':draft['venue'],'year':topic['year'],'relation':'direct_event','kind':'archival_film','source':'https://archive.org/details/'+topic['archiveId'],'rights':acq.get('creator','Universal')+' public-domain archive; series rights and item metadata checked: '+acq['license'],'sourceChecked':True,'description':'Event matched by independently checked historical sources, source metadata and English transcript anchors; unrelated news segments excluded by local CLIP scene checks. Not face/horse biometric identification.','verifiedRanges':media['verifiedRanges']}
 cuts=[{'sourceStart':a,'availableDuration':b-a-.03,'label':draft['sceneLabels'][i]} for i,(a,b) in enumerate(media['verifiedRanges'])]
 pack={'id':id,'directory':directory,'title':episode['title'],'country':topic['country'],'series':episode['series'],'eventKey':topic.get('eventKey',id),'sourceReviewed':True,'curationReportSha256':sha(target/'curation-report.json'),'sourceUrls':episode['sources'],'earliestDay':topic.get('earliestDay','2026-11-25'),'asset':asset,'portraitBackground':'same-source-blur','cuts':cuts,'screenLabels':draft['sceneLabels'],'narrationVariants':[episode['narration']],'voiceVariants':[{'nameRatePercent':0},{'nameRatePercent':-5}],'requiresAlignedSubtitles':True,'editorialStory':contract,'captionNotes':'Kaynakları belirtilmiş gerçek dönem arşivi ve özgün Türkçe tarih anlatımı. Görüntü: kaynaklarda belirtilen kamu malı haber arşivi. Müzik kullanılmadı.'}
 evidence=[]
 for i,source in enumerate(sources):
  shutil.copy2(folder/source['rawFile'],target/f'evidence-{i}.source');evidence.append({'url':source['url'],'sha256':source['sha256']})
 recipe={'directory':directory,'reviewStatus':'facts_rights_cuts_reviewed','reviewedBy':VERSION,'curationReportSha256':sha(target/'curation-report.json'),'episode':episode,'package':pack,'evidence':evidence,'files':[{'file':'archive.mp4','url':'https://archive.org/download/'+topic['archiveId']+'/'+acq['file'],'sha256':acq['sha256']}]}
 registry=read(ROOT/'history-source-recipes.json') or {'version':1,'recipes':[]}
 if any(r['directory']==directory for r in registry['recipes']):raise ValueError('Never overwrite registered recipe')
 registry['recipes'].append(recipe);atomic(ROOT/'history-source-recipes.json',registry)
 return recipe

def step(root=APP,*,model_call=local_model):
 # One writer OR verifier phase per run. Next run resumes its exact evidence snapshot.
 global APP,ROOT,MAINT
 APP=Path(root);ROOT=APP/'data/instagram';MAINT=APP/'data/maintenance'
 cfg=read(ROOT/'history-research-topics.json');used=used_events(APP);registry=read(ROOT/'history-source-recipes.json');registered={r['episode']['id'] for r in registry.get('recipes',[])};registered_events={r.get('package',{}).get('eventKey') for r in registry.get('recipes',[])}
 policy=read(ROOT/'history-auto-editorial-policy.json')
 if not policy.get('enabled'):return {'status':'disabled'}
 from history_source_inventory import unique_unused_recipes
 consumed_hashes=set()
 for receipt_file in ROOT.glob('*/publication.json'):
  if read(receipt_file).get('status') in ('published_verified','published','removed_by_user_request'):
   consumed_hashes.update(a.get('sha256') for a in read(receipt_file.parent/'context-manifest.json').get('assets',{}).values() if a.get('sha256'))
 ready=[r for r in unique_unused_recipes(registry.get('recipes',[]),used,consumed_hashes) if read(ROOT/r['directory']/'source-materialization.json').get('status')=='materialized']
 if len(ready)>=policy.get('sourceTarget',9):return {'status':'source_target_met','ready':len(ready)}
 now=time.time();today=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).date();next_year=max([e['year'] for e in read(ROOT/'gazi-series/ledger.json').get('episodes',[]) if e.get('status')=='published_verified'] or [1926])+1
 topics=[t for t in cfg.get('topics',[]) if not t.get('disabled') and t['id'] not in used|registered and t.get('eventKey',t['id']) not in used|registered_events and (t.get('series')!='gazi' or t['year']==next_year)]
 topics.sort(key=lambda t:(0 if t.get('archiveId') else 1,0 if t.get('series')=='gazi' else 1,t.get('priority',50),t['id']))
 attempted=[]
 for topic in topics:
  folder=ROOT/'history-research'/topic['id'];folder.mkdir(parents=True,exist_ok=True);state=read(folder/'state.json')
  if state.get('nextEligibleAt',0)>now:continue
  try:
   if topic.get('archiveId') and not (folder/'archive-transcript.json').exists():
    from history_archive_media import transcribe
    atomic(folder/'state.json',{'phase':'transcribing_primary_film','pid':os.getpid(),'startedAt':now});transcribe(topic,folder)
    atomic(folder/'state.json',{'phase':'primary_film_ready','nextEligibleAt':0});return {'status':'primary_film_transcribed','topic':topic['id']}
   sources=evidence_sources(APP,topic,folder)
   if topic.get('archiveId'):
    transcript=read(folder/'archive-transcript.json');metadata=read(folder/'archive-metadata.json')['metadata'];rows=transcript['segments']
    hits=[i for i,row in enumerate(rows) if any(a.casefold() in row['text'].casefold() for a in topic.get('archiveKeywords',['Derby','Santa Anita']))]
    selected=sorted({j for i in hits for j in range(max(0,i-2),min(len(rows),i+4))})
    primary={'method':'Offline ASR of primary film, not a newspaper quote','metadataDate':metadata.get('date'),'movieSha256':transcript['inputSha256'],'transcriptSha256':sha(folder/'archive-transcript.json'),'segments':[rows[i] for i in selected]}
    primaryfile=folder/'primary-film-excerpts.json';atomic(primaryfile,primary)
    text='Primary film, dated '+str(metadata.get('date'))+'. Offline English ASR (may contain recognition errors):\n'+' '.join(rows[i]['text'] for i in selected)
    sources.append({'id':len(sources),'url':'https://archive.org/details/'+topic['archiveId'],'publisher':'archive.org','rawFile':primaryfile.name,'sha256':sha(primaryfile),'text':text,'textSha256':hashlib.sha256(text.encode()).hexdigest()})
   for s in sources:s['focusedText']=focus(s['text'],topic.get('anchors',[topic['title']]))
   snapshot=hashlib.sha256(json.dumps([(s['url'],s['sha256']) for s in sources]).encode()).hexdigest()
   draft=read(folder/'draft.json')
   if state.get('sourceSnapshot')!=snapshot or not draft:
    atomic(folder/'state.json',{'phase':'writing','sourceSnapshot':snapshot,'pid':os.getpid(),'startedAt':now})
    draft=model_call(WRITE,{'topic':topic,'sources':prompt_sources(sources),'previousRejectedDraft':read(folder/'rejected-draft.json'),'correctionRequired':state.get('reason')},APP)
    atomic(folder/'last-model-draft.json',draft)
    validate_draft(topic,draft,sources);atomic(folder/'draft.json',draft);atomic(folder/'state.json',{'phase':'awaiting_independent_verifier','sourceSnapshot':snapshot,'nextEligibleAt':0});return {'status':'draft_evidence_checked','topic':topic['id']}
   validate_draft(topic,draft,sources)
   verdict=read(folder/'verifier.json')
   if not verdict or state.get('phase')=='awaiting_independent_verifier':
    verdict=model_call(VERIFY,{'draft':draft,'sources':prompt_sources(sources)},APP);atomic(folder/'verifier.json',verdict)
   validate_verdict(draft,verdict)
   if not topic.get('archiveId'):raise ValueError('Verified text ready; matching licensed moving archive still required')
   from history_archive_media import transcribe,select_range,select_verified_cuts
   if not (folder/'archive-transcript.json').exists():
    atomic(folder/'state.json',{'phase':'transcribing_archive','sourceSnapshot':snapshot,'pid':os.getpid()});transcribe(topic,folder)
    atomic(folder/'state.json',{'phase':'awaiting_archive_event_review','sourceSnapshot':snapshot});return {'status':'archive_transcribed','topic':topic['id']}
   if not (folder/'archive-scene-review.json').exists() or read(folder/'archive-scene-review.json').get('status')!='scene_rules_passed':
    atomic(folder/'state.json',{'phase':'reviewing_archive_event','sourceSnapshot':snapshot,'pid':os.getpid()});select_verified_cuts(folder,select_range(topic,draft,folder))
   recipe=make_recipe(topic,draft,verdict,sources,folder);atomic(folder/'state.json',{'phase':'registered','sourceSnapshot':snapshot,'directory':recipe['directory']});return {'status':'new_source_recipe_registered','topic':topic['id'],'directory':recipe['directory']}
  except Exception as e:
   count=state.get('attempts',0)+1
   bad=read(folder/'last-model-draft.json') or read(folder/'draft.json')
   factual_failure=not (read(folder/'verifier.json').get('approved') is True)
   if factual_failure:
    if bad:atomic(folder/'rejected-draft.json',bad)
    if (folder/'draft.json').exists(): (folder/'draft.json').unlink()
    if (folder/'verifier.json').exists(): (folder/'verifier.json').unlink()
   atomic(folder/'state.json',{'phase':'revision_or_source_retry','attempts':count,'reason':str(e)[:400],'nextEligibleAt':now+(1800 if count>=3 else 300),'sourceSnapshot':locals().get('snapshot')})
   attempted.append({'topic':topic['id'],'reason':str(e)[:200]})
   if len(attempted)>=2:break
 return {'status':'candidate_review_pending','attempts':attempted,'registeredUnused':len(ready),'candidateCount':len(topics)}
if __name__=='__main__':
 import msvcrt
 MAINT.mkdir(parents=True,exist_ok=True);lock=open(MAINT/'history-auto-curator.lock','a+b');lock.write(b'0');lock.flush();lock.seek(0)
 try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
 except OSError:raise SystemExit(0)
 try:
  result=step();result.update(checkedAt=datetime.datetime.now(datetime.timezone.utc).isoformat(),codexRequired=False);atomic(MAINT/'history-auto-curator.json',result);print(json.dumps(result,ensure_ascii=False))
 finally:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1);lock.close()
