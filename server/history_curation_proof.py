"""Immutable proof checks required again at materialization and final release."""
from pathlib import Path
import hashlib,json
from history_research import read,sha,validate_verdict

def verify(root,package,episode=None):
 d=Path(root)/'data/instagram'/package['directory'];p=read(d/'curation-report.json')
 if p.get('status')!='cross_checked' or sha(d/'curation-report.json')!=package.get('curationReportSha256'):raise ValueError('Missing/changed automatic curation proof')
 for name,key in [('draft.json','draftFileSha256'),('verifier.json','verifierFileSha256'),('archive.mp4','sourceSha256'),('archive-scene-review.json','archiveSceneReviewSha256'),('archive-acquisition.json','archiveAcquisitionSha256')]:
  if sha(d/name)!=p.get(key):raise ValueError('Changed curation evidence: '+name)
 if sha(Path(root)/'server/history_archive_media.py')!=p.get('checkerSha256') or sha(Path(root)/'server/history_research.py')!=p.get('researchCheckerSha256'):raise ValueError('Automatic curation checker changed; new proof required')
 draft=read(d/'draft.json');verdict=read(d/'verifier.json');validate_verdict(draft,verdict)
 if hashlib.sha256(draft['narration'].encode()).hexdigest()!=p.get('narrationSha256') or (episode or read(d/'episode.json')).get('narration')!=draft['narration']:raise ValueError('Changed curated narration')
 for i,s in enumerate(p['sources']):
  if sha(d/f'evidence-{i}.source')!=s['sha256']:raise ValueError('Historical evidence checksum changed')
 clip=read(d/'archive-scene-review.json');acq=read(d/'archive-acquisition.json')
 if clip.get('status')!='scene_rules_passed' or clip.get('sourceSha256')!=p['sourceSha256'] or clip.get('checkerSha256')!=p['checkerSha256'] or clip.get('unrelatedScenes')!=0 or clip.get('horseFraction',0)<.6:raise ValueError('Archive scene proof failed')
 if sha(d/'archive-transcript.json')!=clip.get('transcriptSha256') or sha(d/'range-model-review.json')!=clip.get('selectionSha256'):raise ValueError('Film transcript/range proof changed')
 if acq.get('rightsAuthoritySha256') and sha(d/'rights-authority.html')!=acq['rightsAuthoritySha256']:raise ValueError('Series rights evidence changed')
 if sha(d/'archive-metadata.json')!=acq.get('metadataSha256'):raise ValueError('Film licence metadata changed')
 if sha(Path(root)/'review-models/clip-vit-base-patch32/verified-local-model.json')!=clip.get('modelManifestSha256'):raise ValueError('Scene model changed')
 if package['asset']['sha256']!=p['sourceSha256'] or package['asset'].get('verifiedRanges')!=clip.get('verifiedRanges'):raise ValueError('Changed verified film range')
 if clip.get('scope')!='selected_non_overlapping_shots_only' or len(clip.get('cutReports',[]))!=8:raise ValueError('Eight independently checked shots required')
 for row,interval in zip(clip['cutReports'],clip['verifiedRanges']):
  path=(d/row['file']).resolve();path.relative_to(d.resolve())
  if sha(path)!=row['sha256']:raise ValueError('Cut scene report changed')
  part=read(path)
  if part.get('status')!='scene_rules_passed' or part.get('horseFraction',0)<.6 or part.get('unrelatedScenes')!=0 or part.get('sourceSha256')!=p['sourceSha256'] or [part['start'],part['end']]!=interval:raise ValueError('Final cut did not pass unchanged scene rules')
 return True
