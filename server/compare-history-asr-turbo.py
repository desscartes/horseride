"""Independent offline ASR comparison only; never writes publication approval."""
from pathlib import Path
import ctypes,datetime,hashlib,importlib.util,json,os,subprocess,sys,time
APP=Path('D:/Apps/HorseRide');sys.path.insert(0,str(APP/'review-tools'));os.environ['HF_HUB_OFFLINE']='1'
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x00004000)
directory=Path(sys.argv[1]).resolve();directory.relative_to((APP/'data/instagram').resolve());source=directory/'narration.wav';target=directory/'turbo-speech-comparison.json'
source_bytes=source.read_bytes();source_sha=hashlib.sha256(source_bytes).hexdigest();expected=(directory/'narration.txt').read_text(encoding='utf-8-sig');ep=json.loads((directory/'episode.json').read_text(encoding='utf-8-sig'))
start=time.monotonic();model_dir=APP/'review-models/faster-whisper-large-v3-turbo';proof=json.loads((model_dir/'verified-local-model.json').read_text(encoding='utf-8'))
def save(value):
 target.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
try:
 save({'status':'loading_independent_model','startedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'publishing':False})
 from faster_whisper import WhisperModel
 import imageio_ffmpeg,numpy as np
 model=WhisperModel(str(model_dir),device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,local_files_only=True)
 pcm=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i','pipe:0','-vn','-ac','1','-ar','16000','-f','f32le','-'],input=source_bytes,capture_output=True,check=True,timeout=120).stdout
 samples=np.frombuffer(pcm,dtype='<f4').copy();segments,_=model.transcribe(samples,language='tr',beam_size=3,temperature=0,condition_on_previous_text=False,vad_filter=False)
 rows=[{'start':s.start,'end':s.end,'text':s.text} for s in segments];heard=' '.join(s['text'] for s in rows)
 spec=importlib.util.spec_from_file_location('speech',APP/'server/local-speech-review.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 aliases=json.loads((APP/'data/instagram/native-renderer/pronunciations.json').read_text(encoding='utf-8-sig'));aliases.update(ep.get('pronunciations',{}))
 comparison=m.compare(m.spoken_text(expected,aliases),m.spoken_text(heard,aliases),frozenset(m.norm(' '.join(aliases.values()))))
 comparison['criticalNameWarnings']=[{'name':name,'expectedSpokenForm':alias} for name,alias in ep.get('pronunciations',{}).items() if name in expected and not m.name_present(alias,m.spoken_text(heard,aliases))]
 save({'status':'comparison_complete','inputSha256':source_sha,'elapsedSeconds':round(time.monotonic()-start,2),'model':proof['repository'],'revision':proof['revision'],'compute':'CPU int8,2threads','transcript':heard,'segments':rows,'comparison':comparison,'publishing':False,'limitations':'Independent ASR evidence; no prompted expected transcript, no quality threshold changed, not native human listening.'})
 print(json.dumps({'status':'comparison_complete','agreement':comparison['wordSequenceAgreement'],'differences':len(comparison['differences']),'nameWarnings':len(comparison['criticalNameWarnings'])},ensure_ascii=False))
except Exception as e:
 save({'status':'failed','error':type(e).__name__+': '+str(e),'publishing':False});raise
