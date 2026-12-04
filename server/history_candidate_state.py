"""A failed exact candidate is held; repaired source/voice directions may be reviewed anew."""
import hashlib,json

def candidate_fingerprint(package,episode,voice_renderer_sha):
 return hashlib.sha256(json.dumps({'package':package,'episode':episode,'voiceRendererSha256':voice_renderer_sha},sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def rejection_applies(rejection,current_fingerprint):
 if not rejection:return False
 # Legacy holds lack provenance and remain held until explicitly migrated during repair.
 return not rejection.get('candidateFingerprint') or rejection.get('candidateFingerprint')==current_fingerprint
