import{discoveryCaption,inspectDiscoveryCaption}from'./history-discovery.mjs';
import{readFile,writeFile,copyFile,open,unlink,readdir}from'node:fs/promises';import{createHash}from'node:crypto';
import{instagramOwnerActive,instagramProcessIdentity}from'./instagram-owner.mjs';import{readPublicationCadence}from'./instagram-news/cadence.mjs';import{uploadImages,uploadVideo,publish}from'./instagram-agent-io.mjs';import{inspectFinalQuality}from'./history-final-quality.mjs';
const root='data/instagram',read=async p=>JSON.parse((await readFile(p,'utf8')).replace(/^\uFEFF/,'')),maybe=async p=>{try{return await read(p)}catch(e){if(e.code==='ENOENT')return null;throw e}},hash=async p=>createHash('sha256').update(await readFile(p)).digest('hex');
const queued=await maybe(root+'/gazi-documentary-queue.json');const day=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Istanbul',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
const q=queued?.items?.find(item=>item.day===day)??(queued?.day===day?queued:null);
if(!q||q.day!==day){console.log('{"status":"no_current_gazi_documentary"}');process.exit(0)}
const id=q.publicationId;if(!/^history-daily-\d{4}-\d{2}-\d{2}-gazi-\d{4}-narrated-documents$/.test(id)||!id.startsWith('history-daily-'+day+'-'))throw Error('Invalid dated Gazi queue');const dir=root+'/'+id;
const prior=await maybe(dir+'/publication.json');if(prior?.status==='published_verified'){console.log(JSON.stringify(prior));process.exit(0)}if(prior?.status==='publishing_unknown')throw Error('Reconcile uncertain publication; no blind retry');
if(!(await inspectFinalQuality(dir)).approved){console.log('{"status":"waiting_for_exact_gazi_quality_review"}');process.exit(0)}
const policy=await read(root+'/daily-history-policy.json'),config=await read(root+'/agent-config.json');if(!policy.enabled||!policy.autoPublish||!config.enabled)throw Error('Publishing disabled');
const release=await maybe(dir+'/release-schedule.json');
const releaseHour=Number(policy.publishFromHour??10);if(!Number.isInteger(releaseHour)||releaseHour<0||releaseHour>23)throw Error('Invalid Gazi release hour');
const earliest=Date.parse(day+'T'+String(releaseHour).padStart(2,'0')+':00:00+03:00');
if(release&&(release.day!==day||release.publicationId!==id||!Number.isFinite(Date.parse(release.notBefore))))throw Error('Invalid Gazi release schedule');
if(Date.now()<Math.max(earliest,release?Date.parse(release.notBefore):0)){console.log(JSON.stringify({status:'waiting_for_scheduled_release',day}));process.exit(0)}
const ep=await read(dir+'/episode.json'),voice=await read(dir+'/voice-source.json'),ledger=await read(root+'/gazi-series/ledger.json');const next=Math.max(...ledger.episodes.filter(e=>e.status==='published_verified').map(e=>e.year))+1;
if(typeof ep.horse!=='string'||!ep.horse.trim()||!ep.narration.includes(ep.horse))throw Error('Explicit sourced Gazi horse required');
if(ep.year!==next||q.year!==next||ep.series!=='gazi'||voice.voice.day!==day)throw Error('Gazi chronology or voice day mismatch');
for(const e of await readdir(root,{withFileTypes:true})){if(!e.isDirectory()||e.name===id)continue;const m=await maybe(root+'/'+e.name+'/manifest.json'),p=await maybe(root+'/'+e.name+'/publication.json');if(m?.kind==='historical_reel'&&m.date===day&&p?.status==='published_verified')throw Error('Today already has a historical video')}
const cadence=await readPublicationCadence(root,day,new Date().toISOString(),{...config,maxFeedPostsPerDay:config.maxFeedPostsPerDay||3,minFeedGapMinutes:policy.minFeedGapMinutes??15});if(!cadence.due){console.log(JSON.stringify(cadence));process.exit(0)}
const owner=await maybe(root+'/agent.lock');if(owner&&instagramOwnerActive(owner)){console.log('{"status":"publisher_busy"}');process.exit(0)}if(owner)await unlink(root+'/agent.lock');const lock=await open(root+'/agent.lock','wx');await lock.writeFile(JSON.stringify({pid:process.pid,startedAt:instagramProcessIdentity(process.pid)?.start}));await lock.close();
try{
 let manifest=await maybe(dir+'/manifest.json');if(!manifest){const caption=discoveryCaption(await readFile(dir+'/caption.txt','utf8'),ep,(await maybe(root+'/history-discovery.json'))??{});if(caption.length>2200)throw Error('Caption too long');const[cover]=await uploadImages(id,[dir+'/cover.jpg']),video=await uploadVideo(id,dir+'/reel.mp4');await copyFile(dir+'/cover.jpg',dir+'/image.jpg');manifest={id,date:day,account:'ganyan_zekasi',instagramId:'17841441483231653',kind:'historical_reel',mediaType:'REELS',localImage:'image.jpg',imageSha256:cover.sha256,imageUrl:cover.url,localVideo:'reel.mp4',videoSha256:video.sha256,videoUrl:video.url,caption,voice:voice.voice,storySeries:'gazi',storyYear:ep.year,episodeId:ep.id,sourceUrls:ep.sources,presentationProfile:'verified_gazi_documents'};await writeFile(dir+'/manifest.json',JSON.stringify(manifest,null,2),{flag:'wx'})}
 const discoveryReview=inspectDiscoveryCaption(manifest.caption,ep,(await maybe(root+'/history-discovery.json'))??{});await writeFile(dir+'/discovery-review.json',JSON.stringify({...discoveryReview,checkedAt:new Date().toISOString(),manifestSha256:await hash(dir+'/manifest.json')},null,2));
 let completed=false;
 if(!prior)await publish(id,'Prepare');
 for(let i=0;i<15;i++){await publish(id,'Publish');const p=await read(dir+'/publication.json');if(p.status==='published_verified'){
  const current=await read(root+'/gazi-series/ledger.json');if(!current.episodes.some(e=>e.year===ep.year&&e.status==='published_verified')){current.episodes.push({year:ep.year,number:ep.year-1926,horse:ep.horse,title:ep.title,format:'verified_gazi_documents',videoPublished:true,status:p.status,publicationId:id,permalink:p.permalink,publishedAt:p.publishedAt,sourceUrls:ep.sources});await writeFile(root+'/gazi-series/ledger.json',JSON.stringify(current,null,2))}
  await writeFile('data/maintenance/daily-history-engine.json',JSON.stringify({day,status:'published_verified',checkedAt:new Date().toISOString(),directory:'D:/Apps/HorseRide/'+dir,episode:ep.id,url:p.permalink,codexRequired:false},null,2));console.log(JSON.stringify({status:p.status,permalink:p.permalink}));completed=true;break
 }if(p.status==='publishing_unknown')throw Error('Unknown publication requires reconciliation');await new Promise(r=>setTimeout(r,5000))}
 if(!completed)console.log('{"status":"publication_processing"}');
}finally{if((await maybe(root+'/agent.lock'))?.pid===process.pid)await unlink(root+'/agent.lock')}
