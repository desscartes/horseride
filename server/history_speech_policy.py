"""Pinned offline ASR model and checksum-bound checker policy."""
from pathlib import Path
import hashlib,json
TURBO_REPOSITORY='dropbox-dash/faster-whisper-large-v3-turbo'
TURBO_REVISION='0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf'
TURBO_MODEL_SHA='e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da'

def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for chunk in iter(lambda:f.read(4*1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def model_settings(app):
 app=Path(app);policy_path=app/'data/instagram/local-speech-policy.json'
 policy=read(policy_path) if policy_path.exists() else {'model':'small'}
 key=policy.get('model')
 if key not in ('small','large-v3-turbo'):raise ValueError('ASR model must be an installed approved local model')
 directory=app/'review-models'/('faster-whisper-'+key);manifest_path=directory/'verified-local-model.json';manifest=read(manifest_path)
 if key=='large-v3-turbo' and (manifest.get('repository')!=TURBO_REPOSITORY or manifest.get('revision')!=TURBO_REVISION or manifest.get('sha256',{}).get('model.bin')!=TURBO_MODEL_SHA):raise ValueError('ASR manifest does not match the pinned model')
 if not manifest.get('sha256'):raise ValueError('ASR checksum manifest missing')
 tools_directory=None
 cache_path=app/'data/maintenance/asr-fast-cache.json'
 if key=='large-v3-turbo' and cache_path.exists():
  cache=read(cache_path);fast=Path(cache.get('modelDirectory',''))
  if cache.get('modelUnchanged') is True and cache.get('sourceManifestSha256')==sha(manifest_path) and (fast/'verified-local-model.json').exists() and sha(fast/'verified-local-model.json')==sha(manifest_path):
   directory=fast
   tools=Path(cache.get('toolsDirectory',''))
   if cache.get('toolsDirectory') and tools.name=='review-tools' and tools.parent.resolve()==fast.parent.resolve():tools_directory=tools
 return {'key':key,'directory':directory,'manifest':manifest,'manifestPath':manifest_path,'policyPath':policy_path,'toolsDirectory':tools_directory,'compute_type':'int8','cpu_threads':2}

def verify_model_files(settings):
 root=settings['directory'].resolve()
 for name,expected in settings['manifest']['sha256'].items():
  path=(root/name).resolve();path.relative_to(root)
  if sha(path)!=expected:raise ValueError('ASR data checksum mismatch: '+name)

def speech_checker_signature(app):
 app=Path(app);settings=model_settings(app)
 paths=[app/'server/local-speech-review.py',app/'server/history_speech_policy.py',settings['policyPath'],settings['manifestPath']]
 return hashlib.sha256(b''.join(p.read_bytes() for p in paths if p.exists())).hexdigest()
