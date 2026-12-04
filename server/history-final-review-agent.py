"""Evidence-based final review for source-grounded documentary videos.

Writes final-quality-approval.json only when every measurable user criterion passes for the exact
video/voice/narration hashes. Aesthetic taste is approximated by measurable proxies, never claimed as proof.
"""
import argparse, datetime as dt, hashlib, json, pathlib, re, sys
from history_speech_policy import speech_checker_signature

APP = pathlib.Path('D:/Apps/HorseRide')
ROOT = APP / 'data/instagram'
BASELINE = 'fio-rito-visual-v7-native-v6'
BASELINE_SHA = 'e1762d775ac829364c746086086dbbdada5518d38853f73035171b9195881730'
REVIEWER = 'local-final-review-agent-v2'
STILL = {'.jpg', '.jpeg', '.png', '.webp'}


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def has_reviewed_pronunciation(name, aliases):
    keys = {key.casefold() for key in aliases}
    if name.casefold() in keys:
        return True
    return any(len(part) >= 5 and part.casefold() in keys for part in name.split())


def source_notes_match_shots(notes,shots):
    return len(notes)==len(shots) and all(abs(seconds(note[1])-shot['start'])<=.011 and abs(seconds(note[2])-shot['end'])<=.011 and note[9].strip()==shot['label'].replace('{','(').replace('}',')').replace('\\','/').replace('\n',' ') for note,shot in zip(notes,shots))


def information_card_caption_band(path):
    """Own typographic cards must leave the subtitle/source-note region empty."""
    sys.path.insert(0, str(APP/'review-tools'))
    from PIL import Image, ImageStat
    try:
        with Image.open(path) as source:
            image=source.convert('RGB').resize((720,1280))
            region=image.crop((60,980,660,1190));background=ImageStat.Stat(region).median
            pixels=list(region.getdata())
            ink=sum(max(abs(v-background[i]) for i,v in enumerate(pixel))>30 for pixel in pixels)/len(pixels)
        return {'clear':ink<=.003,'inkFraction':round(ink,6),'box':[60,980,660,1190]}
    except (OSError,ValueError) as exc:return {'clear':False,'error':type(exc).__name__}


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else None


def seconds(stamp):
    h, m, s = stamp.split(':')
    return int(h) * 3600 + int(m) * 60 + float(s)


def used_asset_hashes(exclude):
    used = set()
    for receipt in ROOT.glob('*/publication.json'):
        if receipt.parent.resolve() == exclude.resolve():
            continue
        data = load(receipt) or {}
        manifest = load(receipt.parent / 'context-manifest.json') or {}
        if data.get('status') == 'published_verified':
            used.update(a.get('sha256') for a in manifest.get('assets', {}).values())
    return used


def review(directory):
    failures, evidence = [], {}

    def check(name, ok, detail=None):
        evidence[name] = detail if detail is not None else bool(ok)
        if not ok:
            failures.append(name)

    video, voice_wav, narration = directory / 'reel.mp4', directory / 'narration.wav', directory / 'narration.txt'
    for f in (video, voice_wav, narration):
        if not f.exists():
            return ['missing_file:' + f.name], evidence, {}
    hashes = {'videoSha256': sha(video), 'voiceSha256': sha(voice_wav), 'narrationSha256': sha(narration)}
    episode, story = load(directory / 'episode.json') or {}, load(directory / 'story-review.json') or {}
    manifest, context = load(directory / 'context-manifest.json') or {}, load(directory / 'context-review.json') or {}
    qa, speech = load(directory / 'local-video-review.json') or {}, load(directory / 'local-speech-review.json') or {}
    voice = (load(directory / 'voice-source.json') or {}).get('voice', {})
    speech_checker = speech_checker_signature(APP)
    video_checker = hashlib.sha256((APP / 'server/local-video-review.py').read_bytes() + bytes.fromhex(speech_checker)).hexdigest()
    package = None
    for candidate in ROOT.glob('history-bank-*/story-package.json'):
        data = load(candidate)
        if data and data.get('id') == episode.get('id'):
            package = data
    package = package or {}
    if package.get('curationReportSha256'):
        try:
            from history_curation_proof import verify
            check('automatic_source_curation_current', verify(APP, package))
        except Exception as e:
            check('automatic_source_curation_current', False, str(e))
    cuts = package.get('cuts', [])
    planned = manifest.get('timeline', [])
    check('timeline_matches_current_source_package', bool(planned) and len(planned)==len(cuts) and all(abs(float(shot.get('sourceStart',-1))-float(cut.get('sourceStart',-2)))<.01 and shot.get('end',0)-shot.get('start',0)<=cut.get('availableDuration',0)+.02 for shot,cut in zip(planned,cuts)))


    check('documentary_route_only', manifest.get('route') == 'documentary' and not any(a.get('generated') for a in manifest.get('assets', {}).values()))
    check('story_rules_passed', story.get('status') == 'story_rules_passed' and story.get('episodeSha256') == sha(directory / 'episode.json') and episode.get('narration', '').strip() == narration.read_text(encoding='utf-8-sig').strip(), story.get('status'))
    contract = package.get('editorialStory', {})
    names = [p.get('name') for p in contract.get('protagonists', [])] + [contract.get('venue', {}).get('name')]
    aliases = {**(load(ROOT / 'native-renderer/pronunciations.json') or {}), **episode.get('pronunciations', {})}
    unknown = [n for n in names if n and n.casefold() in narration.read_text(encoding='utf-8-sig').casefold() and not has_reviewed_pronunciation(n, aliases)]
    check('story_names_have_reviewed_pronunciation', not unknown, unknown or 'all contract names have a spoken form')

    day = voice.get('day')
    expected_voice = None
    if day:
        expected_voice = 'tr-TR-AhmetNeural' if (dt.date.fromisoformat(day) - dt.date(2026, 11, 3)).days % 2 == 0 else 'tr-TR-EmelNeural'
    check('voice_matches_daily_calendar', day and voice.get('voice') == expected_voice, {'day': day, 'voice': voice.get('voice'), 'expected': expected_voice})
    check('voice_files_match_manifest', manifest.get('voiceSha256') == hashes['voiceSha256'] and manifest.get('narrationSha256') == hashes['narrationSha256'])

    qa_hashes = qa.get('hashes', {})
    check('video_audit_complete_and_fresh', qa.get('status') == 'needs_editorial_review' and qa.get('checkerSha256') == video_checker and all(qa_hashes.get(k) == v for k, v in hashes.items()), qa.get('status'))
    audio, frames = qa.get('audio', {}), qa.get('frames', {})
    check('audio_clean', audio.get('clippedFraction', 1) <= .001 and audio.get('longestSilenceSeconds', 99) <= .8 and audio.get('silentFraction', 1) <= .5, audio)
    check('no_black_or_static_picture', frames.get('blackFraction', 1) == 0 and frames.get('staticFraction', 1) <= .65, frames)

    comparison = speech.get('comparison', {})
    check('speech_audit_fresh', speech.get('inputSha256') == hashes['videoSha256'] and speech.get('checkerSha256') == speech_checker and bool(comparison))
    check('speech_matches_script', not comparison.get('differences') and not comparison.get('criticalNameWarnings') and not comparison.get('unexpectedRepeatedPhrases') and comparison.get('wordSequenceAgreement', 0) >= .85,
          {'agreement': comparison.get('wordSequenceAgreement'), 'toleratedAsrVariants': len(comparison.get('toleratedAsrVariants', []))})

    check('context_passed_for_this_video', context.get('status') == 'context_passed' and context.get('videoSha256') == hashes['videoSha256'], context.get('status'))
    duration = float(manifest.get('duration') or 0)
    moving = sum(s['end'] - s['start'] for s in manifest.get('timeline', []) if pathlib.Path(manifest['assets'][s['asset']]['file']).suffix.lower() not in STILL)
    check('continuous_motion', duration > 0 and moving / duration >= .6 and frames.get('meanFrameChange', 0) >= 3, {'movingFraction': round(moving / duration, 3) if duration else 0, 'meanFrameChange': frames.get('meanFrameChange')})
    check('footage_matches_event', context.get('eventEvidenceSeconds', 0) >= max(4, .5 * duration) and context.get('contextFraction', 0) >= .65, {'eventSeconds': context.get('eventEvidenceSeconds'), 'contextFraction': context.get('contextFraction')})
    check('no_repeated_or_recycled_footage', not context.get('repeatedStills') and not context.get('longStillShots') and not (used_asset_hashes(directory) & {a.get('sha256') for a in manifest.get('assets', {}).values()}))
    rights = all(a.get('rights') and a.get('sourceChecked') and str(a.get('source', '')).startswith('https://') for a in manifest.get('assets', {}).values())
    check('source_rights_recorded', rights and bool(package.get('sourceUrls')) and 'müzik' in package.get('captionNotes', '').casefold() and not any(a.get('kind') == 'music' for a in manifest.get('assets', {}).values()))

    titles = (directory / 'titles.ass').read_text(encoding='utf-8-sig') if (directory / 'titles.ass').exists() else ''
    events = [line.split(',', 9) for line in titles.splitlines() if line.startswith('Dialogue:')]
    card_layout=[]
    for key,item in manifest.get('assets',{}).items():
        description=re.sub(r'[^a-z]','',item.get('description','').casefold())
        if item.get('relation')=='illustration' and any(mark in description for mark in ['originalinformationcard','originaltypographic','originaldatagraphic']):
            card_layout.append({'asset':key,**information_card_caption_band(directory/item['file'])})
    check('information_cards_keep_caption_band_clear',all(row['clear'] for row in card_layout),card_layout)
    notes=[e for e in events if e[3]=='Note'];shots=manifest.get('timeline',[])
    notes_match=source_notes_match_shots(notes,shots)
    check('source_notes_follow_actual_shot_type',notes_match,{'notes':len(notes),'shots':len(shots)})
    english_names=episode.get('englishNames',[])
    if english_names:
        speech_source=load(directory/'voice-source.json') or {}
        primary=speech_source.get('voice',{}).get('voice')
        expected_name_voice='en-US-AriaNeural' if primary=='tr-TR-EmelNeural' else 'en-US-GuyNeural'
        check('brief_english_names_same_gender',len(english_names)<=3 and speech_source.get('englishNames')==sorted(n.casefold() for n in english_names) and speech_source.get('englishNameVoice')==expected_name_voice and speech_source.get('ssmlSha256')==sha(directory/'narration.ssml'),{'primaryVoice':primary,'englishNameVoice':speech_source.get('englishNameVoice'),'names':english_names})

    labels = [e[9].strip() for e in events if e[3] == 'Title']
    subs = [e[9].strip() for e in events if e[3] == 'Sub']
    simultaneous = max((sum(1 for o in events if o[3] != 'Note' and seconds(o[1]) <= seconds(e[1]) < seconds(o[2])) for e in events), default=0)
    check('short_readable_captions', bool(events) and all(len(l) <= 48 for l in labels) and all(len(s.split()) <= 7 for s in subs) and all(seconds(e[2]) - seconds(e[1]) <= 4.1 for e in events if e[3] == 'Title') and simultaneous <= 2,
          {'labels': len(labels), 'longestLabel': max((len(l) for l in labels), default=0), 'maxSimultaneousTextEvents': simultaneous})
    if package.get('requiresAlignedSubtitles'):
        timing = load(directory / 'subtitle-alignment.json') or {}
        timed = timing.get('subtitles', [])
        sub_events = [event for event in events if event[3] == 'Sub']
        aligned = timing.get('status') == 'aligned_to_voice_segments' and timing.get('minimumSimilarity', 0) >= .72 and len(timed) == len(sub_events)
        aligned = aligned and all(abs(seconds(event[1])-part['start']) <= .011 and abs(seconds(event[2])-part['end']) <= .011 and event[9].strip() == part['text'] for event, part in zip(sub_events, timed))
        aligned = aligned and timing.get('voiceSha256') == hashes['voiceSha256'] and timing.get('narrationSha256') == hashes['narrationSha256'] and timing.get('titlesSha256') == sha(directory / 'titles.ass') and timing.get('voiceSpeechReviewSha256') == sha(directory / 'voice-speech-review.json') and timing.get('alignerSha256') == sha(APP / 'server/history_subtitle_alignment.py')
        check('captions_follow_speech_timing', aligned, {'status': timing.get('status'), 'minimumSimilarity': timing.get('minimumSimilarity')})
    return failures, evidence, hashes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=pathlib.Path)
    args = parser.parse_args()
    directory = args.directory.resolve()
    directory.relative_to(ROOT.resolve())
    reviewer_signature=sha(pathlib.Path(__file__))
    failures, evidence, hashes = review(directory)
    if reviewer_signature!=sha(pathlib.Path(__file__)):raise ValueError("Final checker changed during review; retry required")
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    report = {'reviewer': REVIEWER, 'reviewedAt': now, 'failures': failures, 'evidence': evidence, 'hashes': hashes}
    (directory / 'final-review-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    target = directory / 'final-quality-approval.json'
    if failures:
        if target.exists() and (load(target) or {}).get('reviewer') == REVIEWER:
            target.unlink()
        print(json.dumps({'approved': False, 'failures': failures}, ensure_ascii=False))
        sys.exit(2)
    approval = {**hashes, 'speechCheckerSha256': speech_checker_signature(APP), 'videoCheckerSha256': hashlib.sha256((APP / 'server/local-video-review.py').read_bytes() + bytes.fromhex(speech_checker_signature(APP))).hexdigest(), 'reviewerSha256': reviewer_signature, 'status': 'approved', 'baseline': BASELINE, 'baselineSha256': BASELINE_SHA, 'reviewer': REVIEWER, 'reviewedAt': now,
                **{k: True for k in ('storyReviewed', 'voiceReviewed', 'audioReviewed', 'pronunciationReviewed', 'visualReviewed', 'continuousMotionReviewed', 'eventMatchReviewed', 'noRepeatedFootageReviewed', 'sourceRightsReviewed', 'captionsReviewed')},
                'method': 'Automated checks over exact hashes; ASR spelling noise is tolerated only within the recorded bounds.',
                'limitations': 'Subjective aesthetics and native pronunciation are approximated by measurable proxies, not proven.', 'evidence': evidence}
    tmp = target.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(approval, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(target)
    print(json.dumps({'approved': True}))


if __name__ == '__main__':
    main()
