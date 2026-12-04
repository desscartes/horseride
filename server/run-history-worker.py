"""Detached, allowlisted history worker with preserved non-secret user profile and logs."""
from pathlib import Path
import json,os,runpy,sys,traceback
APP=Path('D:/Apps/HorseRide');MAINT=APP/'data/maintenance'
worker=sys.argv[1] if len(sys.argv)==2 else ''
if worker not in ('daily-history-engine.py','prepare-history-stock.py','--probe'):raise SystemExit('Unrecognised history worker')
profile_path=MAINT/'history-worker-profile.json'
if profile_path.exists():
 profile=json.loads(profile_path.read_text(encoding='utf-8-sig'))
 for key in ('USERPROFILE','LOCALAPPDATA','APPDATA','USERNAME','USERDOMAIN','TEMP','TMP'):
  value=profile.get(key)
  if isinstance(value,str) and value and '\x00' not in value:os.environ[key]=value
os.environ['PYTHONUTF8']='1';os.chdir(APP)
if worker=='--probe':
 user=Path(os.environ.get('USERPROFILE',''))
 result={'status':'passed' if user.is_dir() and Path(os.environ.get('LOCALAPPDATA','')).is_dir() else 'failed','pid':os.getpid(),'userProfileDirectoryExists':user.is_dir(),'localAppDataDirectoryExists':Path(os.environ.get('LOCALAPPDATA','')).is_dir(),'publishing':False}
 (MAINT/'history-detached-runtime-probe.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
 raise SystemExit(0 if result['status']=='passed' else 1)
with (MAINT/(Path(worker).stem+'.detached.log')).open('a',encoding='utf-8',buffering=1) as log:
 sys.stdout=log;sys.stderr=log;sys.argv=[str(APP/'server'/worker)]
 try:
  # Source-bank repair runs independently from the same scheduler tick. Never delay a ready daily video behind a model request.
  runpy.run_path(sys.argv[0],run_name='__main__')
 except SystemExit:raise
 except BaseException:traceback.print_exc();raise
