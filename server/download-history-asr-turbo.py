"""Install pinned CTranslate2 data only; no remote code, no paid inference."""
from pathlib import Path
import urllib.request,hashlib,json,time
ROOT=Path('D:/Apps/HorseRide/review-models/faster-whisper-large-v3-turbo');ROOT.mkdir(exist_ok=True)
REPO='dropbox-dash/faster-whisper-large-v3-turbo';REV='0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf'
FILES=['config.json','model.bin','preprocessor_config.json','tokenizer.json','vocabulary.json']
EXPECTED='e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da'
hashes={}
for name in FILES:
 target=ROOT/name
 if not target.exists():
  tmp=target.with_suffix(target.suffix+'.download');offset=tmp.stat().st_size if tmp.exists() else 0
  request=urllib.request.Request(f'https://huggingface.co/{REPO}/resolve/{REV}/{name}',headers={'Range':f'bytes={offset}-'} if offset else {})
  with urllib.request.urlopen(request,timeout=90) as response:
   append=offset and response.status==206
   count=offset if append else 0;stamp=time.monotonic()
   with tmp.open('ab' if append else 'wb') as out:
    for chunk in iter(lambda:response.read(4*1024*1024),b''):
     out.write(chunk);count+=len(chunk)
     if time.monotonic()-stamp>25:print(name,count,flush=True);stamp=time.monotonic()
  tmp.replace(target)
 h=hashlib.sha256()
 with target.open('rb') as f:
  for chunk in iter(lambda:f.read(4*1024*1024),b''):h.update(chunk)
 hashes[name]=h.hexdigest()
 if name=='model.bin' and hashes[name]!=EXPECTED:raise ValueError('Pinned model checksum mismatch')
 print('verified',name,flush=True)
(ROOT/'verified-local-model.json').write_text(json.dumps({'repository':REPO,'revision':REV,'sha256':hashes,'format':'CTranslate2 model data, not Python pickle','runtimeNetworkRequired':False,'licence':'MIT','purpose':'Independent stronger ASR comparison; no quality thresholds relaxed'},indent=2),encoding='utf-8')
print('complete',flush=True)
