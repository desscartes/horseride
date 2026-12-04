"""Independent local source-bank maintenance. No posting, credentials, or Codex dependency."""
from pathlib import Path
import os,sys,json,time,datetime,subprocess,msvcrt
APP=Path('D:/Apps/HorseRide');MAINT=APP/'data/maintenance';sys.path.insert(0,str(APP/'server'))
from history_research import read,atomic

def main():
 policy=read(APP/'data/instagram/history-auto-editorial-policy.json')
 if not policy.get('enabled'):return
 queue=read(APP/'data/instagram/gazi-documentary-queue.json');today=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).date().isoformat()
 if isinstance(queue.get('items'),list):queue=next((x for x in queue['items'] if x.get('day')==today),{})
 if queue.get('day')==today and queue.get('publicationId') and read(APP/'data/instagram'/queue['publicationId']/'publication.json').get('status')!='published_verified':
  atomic(MAINT/'history-source-worker.json',{'status':'deferred_for_current_video_delivery','checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'canPublish':False,'codexRequired':False});return
 priority=read(MAINT/'current-video-priority.json')
 if priority.get('day')==today and priority.get('publicationId') and read(APP/'data/instagram'/priority['publicationId']/'publication.json').get('status')!='published_verified':
  atomic(MAINT/'history-source-worker.json',{'status':'deferred_for_current_video_delivery','checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'canPublish':False,'codexRequired':False});return
 # Background curation must leave memory for the API, SQLite and UI reads.
 import ctypes
 class MemoryStatus(ctypes.Structure):
  _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(name,ctypes.c_ulonglong) for name in ('totalPhysical','availablePhysical','totalPage','availablePage','totalVirtual','availableVirtual','extended')]
 memory=MemoryStatus();memory.length=ctypes.sizeof(memory)
 if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
  raise OSError('Cannot verify available memory for background research')
 if memory.availablePhysical < 6*1024**3:
  atomic(MAINT/'history-source-worker.json',{'status':'deferred_for_application_memory','checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'availableBytes':memory.availablePhysical,'requiredBytes':6*1024**3,'canPublish':False,'codexRequired':False});return
 now=time.time();old=read(MAINT/'history-source-worker.json')
 if now-old.get('lastAttemptUnix',0)<300:return
 profile=read(MAINT/'history-worker-profile.json')
 for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','USERNAME','USERDOMAIN','TEMP','TMP'):
  if profile.get(k):os.environ[k]=profile[k]
 os.environ['PYTHONUTF8']='1';os.chdir(APP)
 atomic(MAINT/'history-source-worker.json',{'status':'running','pid':os.getpid(),'lastAttemptUnix':now,'startedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'canPublish':False,'codexRequired':False})
 with (MAINT/'history-source-worker.log').open('a',encoding='utf-8',buffering=1) as log:
  def run(args,timeout):
   started=time.monotonic();child=subprocess.Popen(list(map(str,args)),cwd=APP,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
   while True:
    atomic(MAINT/'history-source-worker.json',{'status':'running','pid':os.getpid(),'childPid':child.pid,'stage':Path(str(args[1])).name,'lastAttemptUnix':now,'startedAt':datetime.datetime.fromtimestamp(now,datetime.timezone.utc).isoformat(),'checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'canPublish':False,'codexRequired':False})
    try:
     code=child.wait(timeout=min(15,max(.1,timeout-(time.monotonic()-started))))
     if code:raise subprocess.CalledProcessError(code,args)
     return
    except subprocess.TimeoutExpired:
     if time.monotonic()-started>=timeout:
      child.kill();child.wait();raise subprocess.TimeoutExpired(args,timeout)
  try:
   run(['D:/Tools/node-v24.15.0-win-x64/node.exe',APP/'server/history-editor-model-service.mjs'],35)
   try:run([sys.executable,APP/'server/history_archive_discovery.py'],100)
   except Exception as e:print('Discovery retry deferred; cached evidence remains usable: '+type(e).__name__,file=log)
   run([sys.executable,APP/'server/history_auto_curator.py'],1250)
   run([sys.executable,APP/'server/prepare-history-sources.py','--force'],150)
   result={'status':'sources_ready' if read(MAINT/'history-source-preparation.json').get('readySources',0)>0 else 'source_attention_required','curation':read(MAINT/'history-auto-curator.json'),'sources':read(MAINT/'history-source-preparation.json').get('readySources',0),'videoStockReadyDays':sum(d.get('status')=='preflight_passed' for d in read(MAINT/'history-rolling-stock.json').get('days',[]))}
  except Exception as e:result={'status':'retry_required','error':type(e).__name__+': '+str(e)[:350]}
 atomic(MAINT/'history-source-worker.json',{**result,'pid':os.getpid(),'lastAttemptUnix':now,'finishedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'canPublish':False,'codexRequired':False})
if __name__=='__main__':
 MAINT.mkdir(parents=True,exist_ok=True);lock=open(MAINT/'history-source-worker.lock','a+b');lock.write(b'0');lock.flush();lock.seek(0)
 try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
 except OSError:raise SystemExit(0)
 try:main()
 finally:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1);lock.close()
