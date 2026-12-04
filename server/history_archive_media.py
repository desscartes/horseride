"""Public-domain Universal newsreels: metadata/ASR/scene evidence, never inferred identity from pixels."""
from pathlib import Path
import json,os,re,hashlib,urllib.request,urllib.parse,subprocess,sys
from history_research import read,atomic,sha,fetch,local_model
APP=Path(os.environ.get('HORSERIDE_APP_ROOT','D:/Apps/HorseRide'))

def get_metadata(identifier,folder):
 if not re.fullmatch(r'[A-Za-z0-9_-]{8,150}',identifier):raise ValueError('Invalid archive identifier')
 p=folder/'archive-metadata.json'
 if not p.exists():fetch('https://archive.org/metadata/'+identifier,p)
 data=read(p);m=data.get('metadata',{});lic=m.get('licenseurl','');collections=m.get('collection',[])
 if isinstance(collections,str):collections=[collections]
 universal='universal_newsreels' in collections and lic in ('http://creativecommons.org/licenses/publicdomain/','https://creativecommons.org/licenses/publicdomain/','http://creativecommons.org/publicdomain/zero/1.0/','https://creativecommons.org/publicdomain/zero/1.0/')
 united=bool(re.fullmatch(r'ARC-\d+',identifier) and m.get('creator')=='United News' and lic in ('http://creativecommons.org/publicdomain/mark/1.0/','https://creativecommons.org/publicdomain/mark/1.0/') and 'National Archives' in m.get('description',''))
 if united:
  authority=folder/'rights-authority.html'
  if not authority.exists():fetch('https://www.archives.gov/publications/prologue/2015/fall/united-newsreels.html',authority)
  from history_research import extract,folded
  if 'united news is not under copyright' not in folded(extract(authority.read_bytes(),[],APP)):raise ValueError('Official series rights statement missing')
 if not (universal or united):raise ValueError('No explicit supported series rights proof')
 return data

def acquire(topic,folder):
 ident=topic['archiveId'];d=get_metadata(ident,folder)
 if topic.get('year') and not str(d['metadata'].get('date','')).startswith(str(topic['year'])):raise ValueError('Film release year differs from researched event')
 choices=[f for f in d.get('files',[]) if f.get('name','').lower().endswith('.mp4') and 3_000_000<int(f.get('size',0))<90_000_000]
 if not choices:raise ValueError('No bounded MP4 source')
 f=min(choices,key=lambda f:int(f['size']));p=folder/'archive.mp4'
 if not p.exists():
  # archive.org redirects only to archive.org storage hosts, with no authentication.
  url='https://archive.org/download/'+ident+'/'+urllib.parse.quote(f['name'])
  from history_source_materializer import fetch as download
  download(url,p,max_bytes=90_000_000)
 if p.stat().st_size!=int(f['size']) or not f.get('md5') or hashlib.md5(p.read_bytes()).hexdigest()!=f['md5']:raise ValueError('Archive source size/checksum mismatch')
 atomic(folder/'archive-acquisition.json',{'identifier':ident,'file':f['name'],'sha256':sha(p),'metadataSha256':sha(folder/'archive-metadata.json'),'license':d['metadata']['licenseurl'],'creator':d['metadata'].get('creator','Universal'),'rightsAuthoritySha256':sha(folder/'rights-authority.html') if (folder/'rights-authority.html').exists() else None,'bytes':p.stat().st_size})
 return p

def transcribe(topic,folder):
 p=acquire(topic,folder);previous=read(folder/'archive-transcript.json')
 if previous.get('inputSha256')==sha(p):return previous
 # Free the editorial model before loading ASR on this 16 GB machine.
 try:
  req=urllib.request.Request('http://127.0.0.1:11436/api/generate',data=json.dumps({'model':'qwen3:4b-instruct','keep_alive':0}).encode(),headers={'Content-Type':'application/json'})
  urllib.request.urlopen(req,timeout=20).close()
 except Exception:pass
 sys.path.insert(0,str(APP/'review-tools'));from faster_whisper import WhisperModel
 from history_speech_policy import model_settings,verify_model_files
 st=model_settings(APP);verify_model_files(st)
 model=WhisperModel(str(st['directory']),device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,local_files_only=True)
 import numpy as np,imageio_ffmpeg
 pcm=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',str(p),'-t','900','-vn','-ac','1','-ar','16000','-f','f32le','-'],capture_output=True,check=True,timeout=180).stdout
 samples=np.frombuffer(pcm,dtype='<f4').copy()
 seg,info=model.transcribe(samples,language='en',beam_size=3,condition_on_previous_text=False,vad_filter=True)
 rows=[{'start':round(s.start,2),'end':round(s.end,2),'text':s.text,'logProbability':s.avg_logprob} for s in seg]
 result={'inputSha256':sha(p),'language':'en','duration':info.duration,'segments':rows,'method':'Offline English ASR; not proof of historical identity'};atomic(folder/'archive-transcript.json',result);return result

SELECT='''Select ONLY the one horse-racing event matching this sourced draft from the newsreel transcript. Other wars, speeches, motor racing, naval scenes must be excluded. Match at least two distinct event-specific anchors (winner, jockey, venue or named race); metadata and draft must agree. Select a continuous region whose spoken transcript belongs ONLY to this event, with at least45 seconds usable. Do not invent timecodes or infer silent unidentified pictures. Return JSON {approved, start, end, anchors:[{word,excerpt}], reason}. start/end must lie inside the matched transcript sentences, never include adjoining story. Reject ambiguous, mixed or too-short coverage.'''

def select_range(topic,draft,folder):
 transcript=read(folder/'archive-transcript.json');meta=read(folder/'archive-metadata.json')['metadata'];rows=transcript['segments']
 v=local_model(SELECT,{'draft':draft,'metadata':{'title':meta.get('title'),'description':meta.get('description'),'date':meta.get('date')},'transcript':rows},APP);atomic(folder/'range-model-review.json',v)
 a,b=float(v.get('start',-1)),float(v.get('end',-1));anchors=v.get('anchors',[])
 if v.get('approved') is not True or not 0<=a<b<=transcript['duration'] or b-a<45 or len({x.get('word','').casefold() for x in anchors})<2:raise ValueError('Film event range not established')
 if not any(len(x.get('word',''))>=4 and any(x['word'].casefold() in n.casefold() or n.casefold() in x['word'].casefold() for n in draft.get('protagonists',[])) for x in anchors):raise ValueError('Film range lacks a named story protagonist anchor')
 included=' '.join(r['text'] for r in rows if r['start']>=a-1 and r['end']<=b+1).casefold()
 if any(not x.get('excerpt') or x['excerpt'].casefold() not in included or x.get('word','').casefold() not in x['excerpt'].casefold() for x in anchors):raise ValueError('Invented range transcript anchor')
 return {'start':a,'end':b,'anchors':anchors,'sourceSha256':transcript['inputSha256'],'transcriptSha256':sha(folder/'archive-transcript.json'),'selectionSha256':sha(folder/'range-model-review.json')}

def audit_scenes(folder,range_report,source_path=None):
 sys.path.insert(0,str(APP/'review-tools'));import numpy as np,onnxruntime as ort
 from tokenizers import Tokenizer
 from PIL import Image
 import imageio_ffmpeg
 root=APP/'review-models/clip-vit-base-patch32';proof=read(root/'verified-local-model.json')
 for f in proof.get('files',[]):
  if sha(root/f['file'])!=f['sha256']:raise ValueError('Scene model checksum changed')
 if len(proof.get('files',[]))<6:raise ValueError('Scene model missing')
 opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
 text=ort.InferenceSession(str(root/'onnx/text_model_quantized.onnx'),sess_options=opts,providers=['CPUExecutionProvider']);vision=ort.InferenceSession(str(root/'onnx/vision_model_quantized.onnx'),sess_options=opts,providers=['CPUExecutionProvider'])
 labels=['a historical photograph of horses and jockeys racing on a racetrack','a historical photograph of a horse and jockey in a winners enclosure','a historical photograph of spectators watching a horse race','a historical photograph of soldiers, tanks or a war','a historical photograph of a politician speaking at a desk','a historical photograph of ships and a harbor','a historical photograph of motor cars racing','a historical title card with text']
 tok=Tokenizer.from_file(str(root/'tokenizer.json'));tok.enable_padding(pad_id=49407,length=77);tok.enable_truncation(max_length=77);batch=tok.encode_batch(labels);ids=np.array([r.ids for r in batch],dtype=np.int64);mask=np.array([r.attention_mask for r in batch],dtype=np.int64);ins={i.name:(mask if 'mask' in i.name else ids) for i in text.get_inputs()};te=text.run(None,ins)[0];te=te/np.linalg.norm(te,axis=1,keepdims=True)
 p=Path(source_path) if source_path else folder/'archive.mp4';a,b=range_report['start'],range_report['end'];count=max(12,int((b-a)/3));samples=[]
 for i in range(count):
  stamp=a+(b-a)*(i+.5)/count
  raw=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-ss',str(stamp),'-i',str(p),'-frames:v','1','-vf','scale=224:224:force_original_aspect_ratio=increase,crop=224:224','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True,timeout=25).stdout
  pixels=np.frombuffer(raw,dtype=np.uint8).reshape(224,224,3).astype(np.float32)/255;pixels=(pixels-np.array([.48145466,.4578275,.40821073]))/np.array([.26862954,.26130258,.27577711]);pixels=pixels.transpose(2,0,1)[None].astype(np.float32)
  ve=vision.run(None,{vision.get_inputs()[0].name:pixels})[0];ve=ve/np.linalg.norm(ve,axis=1,keepdims=True);s=(ve@te.T)[0];rank=np.argsort(s)[::-1];samples.append({'time':round(stamp,2),'label':int(rank[0]),'margin':round(float(s[rank[0]]-s[rank[1]]),4)})
 forbidden=sum(s['label'] in (3,4,5,6) for s in samples);horses=sum(s['label'] in (0,1) for s in samples)
 passed=forbidden==0 and horses/len(samples)>=.6
 report={**range_report,'status':'scene_rules_passed' if passed else 'scene_revision_required','samples':samples,'labels':labels,'horseFraction':horses/len(samples),'unrelatedScenes':forbidden,'modelManifestSha256':sha(root/'verified-local-model.json'),'checkerSha256':sha(Path(__file__)),'limitations':'CLIP excludes obvious unrelated scene classes; source metadata and transcript, not CLIP, establish event identity. Sampling cannot prove every frame.'};atomic(folder/'archive-scene-review.json',report)
 if not passed:raise ValueError('Source contains unrelated/insufficient racing scenes')
 return report


def select_verified_cuts(folder,range_report):
 """Repair the EDIT, never the acceptance threshold: every selected shot passes the original .6 gate."""
 original=folder/'archive.mp4'
 try:audit_scenes(folder,range_report)
 except ValueError:pass
 broad=read(folder/'archive-scene-review.json')
 if not broad.get('samples'):raise ValueError('Source scene inspection did not complete')
 atomic(folder/'archive-full-range-scene-review.json',broad)
 a,b=range_report['start'],range_report['end'];unsafe=[(max(a,s['time']-3.2),min(b,s['time']+3.2)) for s in broad['samples'] if s['label'] in (3,4,5,6)]
 intervals=[(a,b)]
 for x,y in unsafe:
  revised=[]
  for l,r in intervals:
   if y<=l or x>=r:revised.append((l,r));continue
   if x>l:revised.append((l,x))
   if y<r:revised.append((y,r))
  intervals=revised
 candidates=[]
 for l,r in intervals:
  cursor=l+.05
  while cursor+7<=r-.05:
   candidates.append((cursor,cursor+7));cursor+=7.1
 selected=[];details=[]
 for i,(l,r) in enumerate(candidates[:18]):
  d=folder/'cut-scene-reviews'/str(i);d.mkdir(parents=True,exist_ok=True)
  try:review=audit_scenes(d,{**range_report,'start':l,'end':r},source_path=original)
  except ValueError:continue
  # No bypass: same classifier, >=60% horse frames and zero unrelated frames, on EACH final cut.
  if review.get('status')!='scene_rules_passed':continue
  selected.append([l,r]);details.append({'file':str((d/'archive-scene-review.json').relative_to(folder)).replace('\\','/'),'sha256':sha(d/'archive-scene-review.json')})
  if len(selected)==8:break
 if len(selected)!=8:raise ValueError('Not enough distinct seven-second shots pass unchanged scene rules')
 combined={**range_report,'status':'scene_rules_passed','scope':'selected_non_overlapping_shots_only','verifiedRanges':selected,'cutReports':details,'horseFraction':min(read(folder/d['file'])['horseFraction'] for d in details),'unrelatedScenes':0,'modelManifestSha256':sha(APP/'review-models/clip-vit-base-patch32/verified-local-model.json'),'checkerSha256':sha(Path(__file__)),'originalFullRangeStatus':broad['status'],'thresholdUnchanged':True,'limitations':'All eight selected shots independently pass the unchanged scene gate. Other portions of the newsreel remain excluded. CLIP does not prove historical identity; source metadata, dates and named transcript anchors are required separately.'}
 atomic(folder/'archive-scene-review.json',combined);return combined
