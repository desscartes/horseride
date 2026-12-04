from pathlib import Path
import sys,json,hashlib,datetime,re,subprocess
APP=Path('D:/Apps/HorseRide');sys.path.insert(0,str(APP/'server'))
from history_speech_policy import speech_checker_signature
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def review(d):
 ep=read(d/'episode.json');plan=read(d/'documentary-plan.json');source=read(d/'historical-source-review.json');render=read(d/'documentary-render-report.json');visual=read(d/'editorial-visual-review.json');qa=read(d/'local-video-review.json');speech=read(d/'local-speech-review.json');voice=read(d/'voice-source.json')['voice'];align=read(d/'subtitle-alignment.json')
 actual={k:sha(d/f) for f,k in [('reel.mp4','videoSha256'),('narration.wav','voiceSha256'),('narration.txt','narrationSha256')]};comp=speech['comparison'];day=plan['day'];year=ep['year'];ledger=read(APP/'data/instagram/gazi-series/ledger.json');next_year=max(e['year'] for e in ledger['episodes'] if e.get('status')=='published_verified')+1
 prepared_predecessor=False
 if year==next_year+1:
  queue=read(APP/'data/instagram/gazi-documentary-queue.json')
  for entry in queue.get('items',[queue]):
   pid=entry.get('publicationId','');previous_day=entry.get('day','')
   if entry.get('year')!=next_year or not re.fullmatch(r'history-daily-\d{4}-\d{2}-\d{2}-gazi-'+str(next_year)+r'-narrated-documents',pid):continue
   if datetime.date.fromisoformat(previous_day)+datetime.timedelta(days=7)!=datetime.date.fromisoformat(day):continue
   if datetime.date.fromisoformat(day).weekday()!=4:continue
   proof=subprocess.run(['D:/Tools/node-v24.15.0-win-x64/node.exe',str(APP/'server/history-final-quality.mjs'),str(APP/'data/instagram'/pid)],cwd=APP,capture_output=True,text=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
   try:prepared_predecessor=proof.returncode==0 and json.loads(proof.stdout).get('approved') is True
   except ValueError:prepared_predecessor=False
 checks={
 'correct_episode_and_year':plan['publicationId']==d.name and ep['series']=='gazi' and year==plan['year']==source['year'] and (year==next_year or prepared_predecessor or any(e.get('publicationId')==d.name for e in ledger['episodes'])),
 'native_substantive_story':70<=len(ep['narration'].split())<=150 and all(t.casefold() in ep['narration'].casefold() for t in plan['requiredNarrationTerms']),
 'source_review_bound_to_story':source['status']=='reviewed' and source['publicationId']==d.name and source['narrationSha256']==actual['narrationSha256'],
 'source_files_unchanged':sha(d/plan['sourcePdf'])==source['sourcePdfSha256']==render['sourcePdfSha256'] and sha(d/plan.get('secondarySourcePdf','source-sait-akson.pdf'))==source['memoirPdfSha256']==render['memoirPdfSha256'],
 'render_and_plan_unchanged':all(render[k]==v for k,v in actual.items()) and render['planSha256']==sha(d/'documentary-plan.json') and render['rendererSha256']==sha(APP/'server/render-gazi-source-documents.py'),
 'distinct_source_scenes':len(plan['scenes'])>=8 and len({s['title'] for s in plan['scenes']})==len(plan['scenes']) and render['sceneCount']==len(plan['scenes']),
 'visually_inspected_exact_render':visual['status']=='reviewed' and visual['videoSha256']==actual['videoSha256'] and all(visual.get(k) for k in ['sourcesMatchYear','readableCaptions','noUnrelatedPortraits','noFalseLiveFootageClaim','noClippedText']),
 'voice_calendar':voice['day']==day and voice['voice']==('tr-TR-AhmetNeural' if (datetime.date.fromisoformat(day)-datetime.date(2026,11,3)).days%2==0 else 'tr-TR-EmelNeural'),
 'fresh_full_video_and_speech':qa['hashes']==actual and speech['inputSha256']==actual['videoSha256'] and speech['checkerSha256']==speech_checker_signature(APP),
 'speech_matches_script':comp['wordSequenceAgreement']>=.85 and not any(comp.get(k) for k in ['differences','criticalNameWarnings','unexpectedRepeatedPhrases']),
 'clean_audio':qa['audio']['clippedFraction']<=.001 and qa['audio']['longestSilenceSeconds']<=.8 and qa['audio']['silentFraction']<=.5,
 'no_black_frames':qa['frames']['blackFraction']==0,
 'honest_document_medium':render['liveActionClaimed'] is False and render['foreignYearRacingImagesUsed'] is False and render['musicUsed'] is False and render['quotesFromMemoirWordCount']<=25,
 'voice_aligned_subtitles':align['status']=='aligned_to_voice_segments' and align.get('minimumSimilarity',0)>=.72 and all(len(s['text'].split())<=7 for s in align['subtitles']),
 'duration':30<=render['duration']<=75,
 }
 failures=[k for k,v in checks.items() if not v];report={'status':'approved' if not failures else 'revision_required','profile':'verified_gazi_documents','checks':checks,'failures':failures,'hashes':actual};(d/'gazi-documentary-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 if failures:print(json.dumps(report));return 2
 approval={**actual,'status':'approved','presentationProfile':'verified_gazi_documents','baseline':'gazi-1929-narrated-documents','baselineSha256':'9c75f35a6d6a5e0023532d92b47088dfd2a8f664113ec607adbc03f4825e4c02','reviewer':'local-gazi-documents-v1','reviewerSha256':sha(Path(__file__)),'rendererSha256':render['rendererSha256'],'planSha256':sha(d/'documentary-plan.json'),'sourceReviewSha256':sha(d/'historical-source-review.json'),'visualReviewSha256':sha(d/'editorial-visual-review.json'),'sourcePdfSha256':source['sourcePdfSha256'],'memoirPdfSha256':source['memoirPdfSha256'],'speechCheckerSha256':speech_checker_signature(APP),'reviewedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'continuousMotionReviewed':False,**{k:True for k in ['storyReviewed','voiceReviewed','audioReviewed','pronunciationReviewed','visualReviewed','narratedDocumentaryReviewed','yearFocusReviewed','narrationSyncReviewed','documentSourcesReviewed','sourceRightsReviewed','captionsReviewed']},'limitations':'Source-based document film, not live racing footage. Exact-output ASR and inspected frames do not prove actor-level pronunciation or perfect aesthetics.'}
 (d/'final-quality-approval.json').write_text(json.dumps(approval,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({'status':'approved','profile':approval['presentationProfile']}));return 0
if __name__=='__main__':raise SystemExit(review(Path(sys.argv[1])))
