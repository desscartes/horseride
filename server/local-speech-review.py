"""Offline ASR evidence, not a judge of accent or acting quality."""
from pathlib import Path
import sys,os,json,hashlib,re,difflib,collections,subprocess,argparse,faulthandler,time
from history_speech_policy import model_settings,verify_model_files,speech_checker_signature,sha
APP=Path('D:/Apps/HorseRide');sys.path.insert(0,str(APP/'review-tools'))
os.environ['HF_HUB_OFFLINE']='1';os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
def norm(s):
 # In Turkish ASR,65.000 means sixty-five thousand. Only complete groups
 # of three digits qualify; dates, decimal fractions and sentence boundaries do not.
 s=re.sub(r'(?<![\d.,])\d{1,3}(?:\.\d{3})+(?![\d.,])',lambda m:m.group().replace('.',''),s)
 # Turkish compound ordinals and decimal halves retain their numeric meaning.
 s=re.sub(r'(?<![\d.,])(\d+)[,.]5(?![\d.,])',r'\1 buçuk',s)
 ordinal_units={'birinci':1,'ikinci':2,'üçüncü':3,'dördüncü':4,'beşinci':5,'altıncı':6,'yedinci':7,'sekizinci':8,'dokuzuncu':9}
 tens={'on':10,'yirmi':20,'otuz':30,'kırk':40,'elli':50,'altmış':60,'yetmiş':70,'seksen':80,'doksan':90}
 s=re.sub(r'\b('+'|'.join(tens)+r')\s+('+'|'.join(ordinal_units)+r')\b',lambda m:str(tens[m.group(1).replace('I','ı').replace('İ','i').lower()]+ordinal_units[m.group(2).replace('I','ı').replace('İ','i').lower()]),s,flags=re.I)
 # Separate spoken numbers at sentence boundaries: '1956. On dokuz' is not 1975.
 sentences=re.split(r'(?<=[.!?;])\s+|\n+',s)
 if len(sentences)>1:return [token for sentence in sentences for token in norm(sentence)]
 s=s.lower().replace('\u0307','').replace('ı','i').replace('’',"'").replace('â','a').replace('î','i').replace('û','u')
 s=s.replace('primerole','primerol');tokens=re.findall(r'\w+',s.replace("'",''),re.UNICODE)
 numbers={'sifir':0,'bir':1,'iki':2,'üç':3,'dört':4,'beş':5,'alti':6,'yedi':7,'sekiz':8,'dokuz':9,'on':10,'yirmi':20,'otuz':30,'kirk':40,'elli':50,'altmiş':60,'yetmiş':70,'seksen':80,'doksan':90}
 ordinals={'birinci':'1','ikinci':'2','üçüncü':'3','dördüncü':'4','beşinci':'5','altinci':'6','yedinci':'7','sekizinci':'8','dokuzuncu':'9','onuncu':'10'}
 tokens=[ordinals.get(token,token) for token in tokens]
 def number_parts(token):
  for suffix in ('nin','nun','nün','in','un','ün','den','dan','ten','tan','de','da','te','ta'):
   if token.endswith(suffix) and token[:-len(suffix)] in numbers:return token[:-len(suffix)],suffix
  return token,''
 out=[];i=0
 while i<len(tokens):
  if tokens[i].isdigit() and i+1<len(tokens) and tokens[i+1] in ('yüz','bin'):
   scale=100 if tokens[i+1]=='yüz' else 1000
   if 0<int(tokens[i])<scale:out.append(str(int(tokens[i])*scale));i+=2;continue
  if tokens[i].isdigit() and i+1<len(tokens) and tokens[i+1] in ('100','1000') and 0<int(tokens[i])<int(tokens[i+1]):
   out.append(str(int(tokens[i])*int(tokens[i+1])));i+=2;continue
  first,suffix=number_parts(tokens[i])
  if first not in numbers and tokens[i] not in ['yüz','bin']:out.append(tokens[i]);i+=1;continue
  total=current=0;number_suffix=''
  while i<len(tokens):
   t,suffix=number_parts(tokens[i])
   if t not in numbers and t not in ['yüz','bin']:break
   if t=='yüz':current=max(1,current)*100
   elif t=='bin':total+=max(1,current)*1000;current=0
   else:current+=numbers[t]
   i+=1
   if suffix:number_suffix=suffix;break
  out.append(str(total+current)+number_suffix)
 return out
def fold(text):
 return text.replace('ğ','g').replace('ş','s').replace('ç','c').replace('ö','o').replace('ü','u').replace('c','k').replace('z','s')
def similar(a,b):return difflib.SequenceMatcher(None,fold(''.join(a)),fold(''.join(b)),autojunk=False).ratio()
# Small CPU ASR mis-spells foreign names; tolerated pairs stay recorded and never cover numbers, deletions or protected names.
def compare(expected,heard,protected=frozenset()):
 a,b=norm(expected),norm(heard);match=difflib.SequenceMatcher(None,a,b,autojunk=False)
 changes=[];tolerated=[];loose=0
 for op,i,j,k,l in match.get_opcodes():
  if op=='equal':continue
  x,y=a[i:j],b[k:l];item={'expected':' '.join(x),'heard':' '.join(y)}
  if op=='replace' and x and y and not any(t.isdigit() for t in x+y):
   score=similar(x,y)
   if score>=.72:tolerated.append({**item,'similarity':round(score,3),'tier':'phonetic_asr_variance'});continue
   if len(x)==1 and len(y)==1 and score>=.55 and x[0] not in protected and loose<2:loose+=1;tolerated.append({**item,'similarity':round(score,3),'tier':'single_word_asr_noise'});continue
  changes.append(item)
 def grams(tokens):return collections.Counter(tuple(tokens[i:i+5]) for i in range(max(0,len(tokens)-4)))
 ga,gb=grams(a),grams(b)
 repeats=[' '.join(g) for g,c in gb.items() if c>max(1,ga[g])]
 return {'wordSequenceAgreement':match.ratio(),'differences':changes,'toleratedAsrVariants':tolerated,'unexpectedRepeatedPhrases':repeats,
  'status':'review_required' if match.ratio()<.8 or repeats or changes else 'transcript_consistent_not_pronunciation_approval'}

def spoken_text(text,aliases):
 if not aliases:return text
 key=lambda value:value.casefold().replace('\u0307','').replace('ı','i')
 lookup={}
 for name,value in aliases.items():
  normalized=key(name)
  if normalized in lookup and lookup[normalized]!=value:raise ValueError('Conflicting case-insensitive pronunciation aliases: '+name)
  lookup[normalized]=value
 pattern=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(k) for k in sorted(aliases,key=len,reverse=True))+r')(?!\w)',re.IGNORECASE)
 return pattern.sub(lambda m:lookup[key(m.group())],text)

def name_present(alias,heard):
 target=norm(alias);tokens=norm(heard)
 suffixes={'','a','e','i','u','ü','da','de','ta','te','dan','den','tan','ten','in','un','ün','nin','nun','nün','daki','deki'}
 for i in range(len(tokens)-len(target)+1):
  span=tokens[i:i+len(target)]
  if target and span[:-1]==target[:-1] and span[-1].startswith(target[-1]) and span[-1][len(target[-1]):] in suffixes:return True
 for width in (len(target),len(target)+1):
  for i in range(len(tokens)-width+1):
   if target and similar(target,tokens[i:i+width])>=.72:return True
 for token in tokens:
  if target and similar(target,[token])>=.9:return True
 return False
def parent_name_identified(name,expected,heard,pronunciations):
 # A nickname is redundant only if its full named identity independently passed.
 return any(other!=name and other in expected and re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)',other,re.IGNORECASE) and name_present(alias,heard) for other,alias in pronunciations.items())

def bounded_segments(rows,duration):
 valid=[];outside=[]
 for row in rows:
  if row['start']>=duration or (row['start']>=duration-.5 and row['end']>duration+.5):outside.append(row);continue
  valid.append({**row,'end':min(row['end'],duration)})
 return valid,outside
def main():
 parser=argparse.ArgumentParser();parser.add_argument('source',type=Path);parser.add_argument('--report-name',choices=['local-speech-review.json','voice-speech-review.json'],default='local-speech-review.json');args=parser.parse_args()
 source=args.source.resolve();directory=source.parent;source_bytes=source.read_bytes();input_sha=hashlib.sha256(source_bytes).hexdigest()
 expected_bytes=(directory/'narration.txt').read_bytes();expected=expected_bytes.decode('utf-8-sig')
 epfile=directory/'episode.json';ep=json.loads(epfile.read_text(encoding='utf-8-sig')) if epfile.exists() else {}
 aliasfile=APP/'data/instagram/native-renderer/pronunciations.json'
 aliases=json.loads(aliasfile.read_text(encoding='utf-8-sig')) if aliasfile.exists() else {};aliases.update(ep.get('pronunciations',{}))
 settings=model_settings(APP);signature=speech_checker_signature(APP);started=time.monotonic()
 diagnostic=(directory/(args.report_name+'.diagnostic.log')).open('a',encoding='utf-8')
 def stage(name):diagnostic.write(json.dumps({'stage':name,'elapsedSeconds':round(time.monotonic()-started,2),'model':settings['key']})+'\n');diagnostic.flush()
 faulthandler.dump_traceback_later(120,repeat=True,file=diagnostic)
 try:
  for name in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ.setdefault(name,'2')
  stage('verifying_pinned_model_files');verify_model_files(settings)
  stage('importing_faster_whisper')
  if settings.get('toolsDirectory'):sys.path.insert(0,str(settings['toolsDirectory']))
  from faster_whisper import WhisperModel
  import numpy as np,imageio_ffmpeg
  stage('loading_local_model');model=WhisperModel(str(settings['directory']),device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,local_files_only=True)
  pcm=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i','pipe:0','-t','120','-vn','-ac','1','-ar','16000','-f','f32le','-'],input=source_bytes,capture_output=True,check=True,timeout=180).stdout
  samples=np.frombuffer(pcm,dtype='<f4').copy();stage('transcribing')
  segments,info=model.transcribe(samples,language='tr',beam_size=3,temperature=0,condition_on_previous_text=False,vad_filter=False)
  rows,outside=bounded_segments([{'start':row.start,'end':row.end,'text':row.text,'averageLogProbability':row.avg_logprob} for row in segments],len(samples)/16000)
  heard=' '.join(row['text'] for row in rows)
  comparison=compare(spoken_text(expected,aliases),spoken_text(heard,aliases),frozenset(norm(' '.join(aliases.values()))))
  warnings=[]
  for name,alias in ep.get('pronunciations',{}).items():
   if name in expected and not name_present(alias,spoken_text(heard,aliases)) and not parent_name_identified(name,expected,spoken_text(heard,aliases),ep.get('pronunciations',{})):
    prefix=' '.join(norm(alias))[:3];spans=[{'start':row['start'],'end':row['end'],'heard':row['text']} for row in rows if prefix in ' '.join(norm(row['text']))]
    warnings.append({'name':name,'expectedSpokenForm':alias,'segmentsToListen':spans,'action':'Listen to the name; ASR mismatch alone cannot prove mispronunciation'})
  comparison['wordDifferencesToListen']=[]
  for difference in comparison['differences']:
   fragment=' '.join(norm(difference['heard']))
   if fragment:comparison['wordDifferencesToListen'].append({**difference,'segments':[{'start':row['start'],'end':row['end']} for row in rows if fragment in ' '.join(norm(row['text']))]})
  comparison['criticalNameWarnings']=warnings
  if warnings:comparison['status']='review_required'
  if speech_checker_signature(APP)!=signature or sha(source)!=input_sha or sha(directory/'narration.txt')!=hashlib.sha256(expected_bytes).hexdigest():raise ValueError('Checker, policy, or input changed during ASR review; retry required')
  report={'version':'local-speech-review-v1','checkerSha256':signature,'checkerCapturedAtStart':True,'modelManifestSha256':sha(settings['manifestPath']),'inputSha256':input_sha,'input':str(source),'expectedNarrationSha256':hashlib.sha256(expected_bytes).hexdigest(),'engine':'faster-whisper 1.2.1 / '+settings['key']+' / CPU int8','modelRepository':settings['manifest']['repository'],'modelRevision':settings['manifest']['revision'],'elapsedSeconds':round(time.monotonic()-started,2),'transcript':heard,'segments':rows,'outOfBoundsSegments':outside,'comparison':comparison,'autoApproval':False,'networkCalls':0,'expectedTranscriptPrompt':False,'limitation':'Agreement cannot establish native pronunciation, emphasis, natural acting or correct foreign-name phonetics.'}
  target=directory/args.report_name;temporary=target.with_suffix('.json.tmp');temporary.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');temporary.replace(target);stage('complete')
  print(json.dumps({'status':comparison['status'],'agreement':comparison['wordSequenceAgreement'],'model':settings['key'],'autoApproval':False}))
 finally:faulthandler.cancel_dump_traceback_later();diagnostic.close()
if __name__=='__main__':main()
