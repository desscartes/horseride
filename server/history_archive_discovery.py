"""Renew unapproved event leads from a public-domain collection and official record books."""
from pathlib import Path
import datetime,json,re,urllib.parse
from history_research import fetch,read,atomic
APP=Path('D:/Apps/HorseRide');ROOT=APP/'data/instagram';MAINT=APP/'data/maintenance'
def spoken(n):
 ones=['','bir','iki','üç','dört','beş','altı','yedi','sekiz','dokuz'];tens=['','on','yirmi','otuz','kırk','elli','altmış','yetmiş','seksen','doksan'];return 'bin '+('dokuz' if n//100%10==9 else 'sekiz')+' yüz '+tens[n%100//10]+(' '+ones[n%10] if n%10 else '')
def main(force=False):
 p=MAINT/'history-archive-leads.json';old=read(p)
 if old.get('checkedAt') and not force and (datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(old['checkedAt'])).total_seconds()<86400:return old
 q='(collection:universal_newsreels OR creator:"United News") AND (description:"Kentucky Derby" OR description:"Santa Anita Handicap")'
 url='https://archive.org/advancedsearch.php?'+urllib.parse.urlencode({'q':q,'output':'json','rows':200,'fl[]':['identifier','description','title','date','creator']},doseq=True)
 raw=MAINT/'history-archive-leads-response.json';fetch(url,raw);docs=read(raw).get('response',{}).get('docs',[]);cfg=read(ROOT/'history-research-topics.json');topics=cfg.setdefault('topics',[]);ids={t['id'] for t in topics};added=[]
 for row in docs:
  ident=row.get('identifier','');description=str(row.get('description',''));match=re.match(r'(19\d\d)',ident) or re.match(r'(19\d\d)',str(row.get('date','')))
  if not match:continue
  year=int(match[1]);kind='kentucky' if 'kentucky derby' in description.casefold() else 'santa-anita' if 'santa anita handicap' in description.casefold() else None
  if not kind or ('preakness' in description.casefold() and not re.search(r'(?:shows the running of|the) kentucky derby',description,re.I)):continue
  id=f'{kind}-{year}-archive-report';event=f'{kind}-{year}'
  if id in ids:continue
  if kind=='kentucky':
   book='1875-1917' if year<=1917 else '1918-1963' if year<=1963 else '1964-2023'
   official='https://www.kentuckyderby.com/wp-content/uploads/sites/2/2023/10/Kentucky-Derby-'+book+'.pdf';venue='Churchill Downs'
  else:official='https://www.santaanita.com/assets/71tzd15sgbj0/7CnboqXSMSBtqX2P4S9nLy/5d871722af394972bfb14d1c8761c03a/LATC22_Media-Guide.pdf';venue='Santa Anita'
  topics.append({'id':id,'eventKey':event,'country':'US','series':'world','year':year,'yearSpoken':spoken(year),'title':f'{venue} {year} reported event','anchors':[str(year),venue,kind.replace('-',' ')],'sources':['https://archive.org/metadata/'+ident,official],'archiveId':ident,'priority':20,'tags':['#YarışTarihi','#'+venue.replace(' ','')]});ids.add(id);added.append(id)
 atomic(ROOT/'history-research-topics.json',cfg);result={'checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'added':added,'discovered':len(docs),'approved':False,'canPublish':False};atomic(p,result);return result
if __name__=='__main__':print(json.dumps(main(),ensure_ascii=False))
