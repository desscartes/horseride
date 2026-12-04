"""Hash-bound review for an explicitly requested narrated archive-document film.
This does not pretend a newspaper pan is continuous live-action horse footage.
"""
from pathlib import Path
import sys,json,hashlib,datetime
APP=Path('D:/Apps/HorseRide');sys.path.insert(0,str(APP/'server'))
from history_speech_policy import speech_checker_signature
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def review(d):
 ep=load(d/'episode.json');direction=load(d/'user-direction.json');render=load(d/'documentary-render-report.json')
 qa=load(d/'local-video-review.json');speech=load(d/'local-speech-review.json');visual=load(d/'editorial-visual-review.json');voice=load(d/'voice-source.json')['voice']
 actual={k:sha(d/n) for n,k in [('reel.mp4','videoSha256'),('narration.wav','voiceSha256'),('narration.txt','narrationSha256')]}
 checks={
 'specific_authorized_presentation':direction['id']=='gazi-1929-documents-20261123' and direction['publicationId']==d.name and direction['requestedYear']==1929 and direction['narrationRequired'] is True,
 'year_focus':ep['year']==render['year']==1929 and 'otuz dokuz' not in ep['narration'] and '1939' not in ep['narration'],
 'substantive_year_story':70<=len(ep['narration'].split())<=150 and all(x in ep['narration'] for x in ['yirmi bir Haziran','Celal Bayar','Jimmy Clark','Olgo']),
 'accurate_age_condition':any(x in ep['narration'].casefold() for x in ['üç ve yukarı yaşlı','üç yaşındaki ve daha yaşlı']),
 'exact_narration':(d/'narration.txt').read_text(encoding='utf-8-sig')==ep['narration'],
 'render_hashes_match':all(render[k]==v for k,v in actual.items()),
 'primary_1929_news_unchanged':sha(d/'source-milliyet-1929-06-22.pdf')==render['sourcePdfSha256'],
 'memoir_unchanged':sha(d/'source-sait-akson.pdf')==render['memoirPdfSha256'],
 'visual_review_for_exact_video':visual['status']=='reviewed' and visual['videoSha256']==actual['videoSha256'] and all(visual.get(k) is True for k in ['onlyRelevant1929Documents','noUnrelatedPortraits','readableCaptions','newsAndMemoirDistinguished','noFalseLiveFootageClaim']),
 'real_narration_present':render['duration']>=30 and render['duration']<=75 and voice['day']==direction['day'],
 'correct_daily_voice':voice['voice']==('tr-TR-AhmetNeural' if (datetime.date.fromisoformat(voice['day'])-datetime.date(2026,11,3)).days%2==0 else 'tr-TR-EmelNeural'),
 'fresh_video_audit':qa['hashes']==actual,
 'fresh_speech_audit':speech['inputSha256']==actual['videoSha256'] and speech['checkerSha256']==speech_checker_signature(APP),
 'speech_consistent':speech['comparison']['wordSequenceAgreement']>=.85 and not any(speech['comparison'].get(k) for k in ['differences','criticalNameWarnings','unexpectedRepeatedPhrases']),
 'clean_audio':qa['audio']['clippedFraction']<=.001 and qa['audio']['longestSilenceSeconds']<=.8 and qa['audio']['silentFraction']<=.5,
 'no_black_frames':qa['frames']['blackFraction']==0,
 'document_motion_honest':render['liveActionClaimed'] is False and render['foreignYearRacingImagesUsed'] is False,
 'voice_synchronized_captions':render['subtitlesAlignedToVoice'] is True and load(d/'subtitle-alignment.json')['status']=='aligned_to_voice_segments',
 'limited_quotation_no_music':render['quotesFromMemoirWordCount']<=25 and render['musicUsed'] is False,
 }
 failures=[k for k,v in checks.items() if not v]
 report={'profile':'narrated_archival_documents','status':'approved' if not failures else 'revision_required','checks':checks,'failures':failures,'hashes':actual,'limitations':'Offline speech agreement and inspected frames are measurable evidence; they do not prove actor-level delivery or perfect phoneme timing. Newspaper motion is document editing, not historical live-action film.'}
 (d/'year-documentary-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 if failures:print(json.dumps(report));return 2
 approval={**actual,'status':'approved','presentationProfile':'narrated_archival_documents','userDirectionId':direction['id'],'userDirectionSha256':sha(d/'user-direction.json'),'baseline':'fio-rito-visual-v7-native-v6','baselineSha256':'e1762d775ac829364c746086086dbbdada5518d38853f73035171b9195881730','storyReviewed':True,'voiceReviewed':True,'audioReviewed':True,'pronunciationReviewed':True,'visualReviewed':True,'continuousMotionReviewed':False,'narratedDocumentaryReviewed':True,'yearFocusReviewed':True,'narrationSyncReviewed':True,'documentSourcesReviewed':True,'sourceRightsReviewed':True,'captionsReviewed':True,'reviewer':'local-year-documentary-review-v1','reviewerSha256':sha(Path(__file__)),'speechCheckerSha256':speech_checker_signature(APP),'sourcePdfSha256':render['sourcePdfSha256'],'memoirPdfSha256':render['memoirPdfSha256'],'reviewedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'method':'Explicit year-focused narrated-document direction + primary newspaper/memoir source review + visually inspected exact output + full-output offline speech/audio/video tests','limitations':report['limitations']}
 (d/'final-quality-approval.json').write_text(json.dumps(approval,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({'status':'approved','profile':report['profile']}));return 0
if __name__=='__main__':raise SystemExit(review(Path(sys.argv[1])))
