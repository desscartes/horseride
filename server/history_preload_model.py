"""Sequentially warm installed GGUF pages before background mmap; no download or model change."""
from pathlib import Path
import json,time,os,datetime,ctypes
ROOT=Path('D:/Models/HorseRide');APP=Path('D:/Apps/HorseRide')
def warm():
 manifest=json.loads((ROOT/'manifests/registry.ollama.ai/library/qwen3/4b-instruct').read_text())
 rows=[];start=time.monotonic()
 for layer in manifest['layers']:
  if layer['mediaType']!='application/vnd.ollama.image.model':continue
  digest=layer['digest'];assert digest.startswith('sha256:') and len(digest)==71
  path=ROOT/'blobs'/digest.replace(':','-');assert path.stat().st_size==layer['size']
  count=0
  with path.open('rb',buffering=8*1024*1024) as f:
   while True:
    data=f.read(8*1024*1024)
    if not data:break
    count+=len(data)
  rows.append({'digest':digest,'bytesRead':count})
 r={'status':'sequential_warmup_completed','checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'seconds':round(time.monotonic()-start,2),'files':rows,'modelChanged':False,'canApproveContent':False}
 p=APP/'data/maintenance/history-local-model-warmup.json';p.write_text(json.dumps(r,indent=2),encoding='utf-8');print(json.dumps(r));return r
if __name__=='__main__':warm()
