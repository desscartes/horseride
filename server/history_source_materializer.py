"""Materialize vetted story recipes; downloads are evidence, never editorial approval.
No model/API key. New web discoveries remain candidates until their claims/cuts are verified.
"""
from pathlib import Path
import hashlib,json,os,re,time,urllib.request,urllib.parse,datetime,shutil
ALLOWED={'archive.org','www.archives.gov','www.kentuckyderby.com','www.santaanita.com','gazi.tjk.org','www.tjk.org','medya-cdn.tjk.org','nek.istanbul.edu.tr','www.racingmuseum.org','oregonnews.uoregon.edu','www.derbymuseum.org'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else {}
def atomic(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);t=p.with_name(p.name+f'.{os.getpid()}.tmp');t.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8');t.replace(p)
def safe_url(url):
 u=urllib.parse.urlparse(url)
 archive_cdn=bool(re.fullmatch(r'(?:ia|dn)\d+\.(?:(?:us|eu|ca)\.)?archive\.org',u.hostname or ''))
 if u.scheme!='https' or (u.hostname not in ALLOWED and not archive_cdn) or u.username or u.password:raise ValueError('Source URL outside fixed public-source allowlist')
 return url
def fetch(url,path,max_bytes=80_000_000):
 safe_url(url);tmp=path.with_suffix(path.suffix+'.download');path.parent.mkdir(parents=True,exist_ok=True)
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'HorseRideSourceReview/1.0 (public historical racing research)'}),timeout=35) as r, tmp.open('wb') as out:
   safe_url(r.url);count=0
   while True:
    block=r.read(262144)
    if not block:break
    count+=len(block)
    if count>max_bytes:raise ValueError('Source download exceeds bounded size')
    out.write(block)
  if not count:raise ValueError('Empty source response')
  tmp.replace(path)
 finally:
  if tmp.exists():tmp.unlink()
 return sha(path)
def recipe_valid(r):
 return bool(re.fullmatch(r'history-bank-[a-z0-9-]+',r.get('directory','')) and r.get('reviewStatus')=='facts_rights_cuts_reviewed' and r.get('package',{}).get('id')==r.get('episode',{}).get('id') and r.get('evidence') and r.get('files'))
def materialize(root,r,*,downloader=fetch):
 if not recipe_valid(r):raise ValueError('Unreviewed/incomplete recipe must never become a reviewed package')
 base=root/'data/instagram';target=base/r['directory'];target.mkdir(parents=True,exist_ok=True)
 # Immutable recipes may repair missing files but may not rewrite a published/reserved draft.
 signature=hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
 old=read(target/'source-materialization.json')
 if (target/'publication.json').exists():raise ValueError('Publication history is immutable')
 if (target/'story-package.json').exists() and old.get('recipeSha256')!=signature:raise ValueError('Changed recipe requires a new reviewed package version')
 evidence=[]
 for i,e in enumerate(r['evidence']):
  p=target/f'evidence-{i}.source';expected=e['sha256']
  if not p.exists() or sha(p)!=expected:
   got=downloader(e['url'],p,max_bytes=12_000_000)
   if got!=expected:raise ValueError('Source evidence changed; re-review required, not automatically accepted')
  evidence.append({'url':e['url'],'sha256':sha(p)})
 for a in r['files']:
  p=(target/a['file']).resolve();p.relative_to(target.resolve())
  if not p.exists() or sha(p)!=a['sha256']:
   got=downloader(a['url'],p)
   if got!=a['sha256']:raise ValueError('Asset checksum mismatch')
 pack=r['package'];assets=pack.get('assets',{'archive':pack['asset']})
 for a in assets.values():
  p=(target/a['file']).resolve();p.relative_to(target.resolve())
  if not p.exists() or sha(p)!=a['sha256']:raise ValueError('Missing or changed source asset')
 if r.get('reviewedBy')=='local-evidence-editor-v1':
  from history_curation_proof import verify
  verify(root,pack,r['episode'])
 atomic(target/'episode.json',r['episode']);atomic(target/'story-package.json',pack)
 atomic(target/'source-materialization.json',{'status':'materialized','recipeSha256':signature,'evidence':evidence,'checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'factsApprovedBy':'explicit checked recipe, not download success','codexRequired':False})
 return pack
def discover(root):
 q='collection:universal_newsreels AND (description:horse OR description:preakness OR description:derby)'
 url='https://archive.org/advancedsearch.php?'+urllib.parse.urlencode({'q':q,'output':'json','rows':100,'fl[]':['identifier','description','title']},doseq=True)
 path=root/'data/maintenance/history-source-discovery.json';down=root/'data/maintenance/history-source-discovery-response.json'
 fetch(url,down,max_bytes=2_000_000);docs=read(down).get('response',{}).get('docs',[])
 atomic(path,{'checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'candidates':docs,'status':'discovered_not_approved','canPublish':False,'reason':'Discovery text is a lead; rights, claims and exact event ranges still require validation.'})
 return len(docs)
