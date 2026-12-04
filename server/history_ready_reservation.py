from pathlib import Path
import json,subprocess,datetime,os,re
APP=Path('D:/Apps/HorseRide');ROOT=APP/'data/instagram'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else {}
def atomic(p,value):
 t=p.with_name(p.name+f'.{os.getpid()}.tmp');t.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8');t.replace(p)
def reserve(day,package):
 today=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).date()
 if not 1<=(datetime.date.fromisoformat(day)-today).days<=14:return False
 if not re.fullmatch(r'history-bank-[a-z0-9-]+',package):return False
 ep=read(ROOT/package/'episode.json');out=ROOT/f'history-daily-{day}-{ep.get("id","")}'
 receipt=read(APP/'data/maintenance'/f'daily-history-preflight-{day}.json')
 if receipt.get('status')!='preflight_passed' or Path(receipt.get('directory','')).name!=out.name:return False
 result=subprocess.run(['D:/Tools/node-v24.15.0-win-x64/node.exe',str(APP/'server/history-final-quality.mjs'),str(out)],cwd=APP,capture_output=True,text=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
 try:q=json.loads(result.stdout)
 except ValueError:return False
 if result.returncode or q.get('approved') is not True:return False
 selection={'day':day,'packageDirectory':package,'episodeId':ep['id'],'videoSha256':q['actual']['videoSha256'],'reservedFrom':'Exact approved preflight media; local stock worker','reservedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 for folder in ['history-days','history-preflight-days']:atomic(ROOT/folder/f'{day}-autonomous.json',selection)
 atomic(out/'release-schedule.json',{'day':day,'publicationId':out.name,'notBefore':day+'T10:00:00+03:00'})
 return True
