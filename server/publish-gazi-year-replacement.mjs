import{readFile,writeFile,copyFile}from'node:fs/promises';import{createHash}from'node:crypto';
import{uploadImages,uploadVideo,publish}from'./instagram-agent-io.mjs';import{inspectFinalQuality}from'./history-final-quality.mjs';
const id='history-daily-2026-11-24-gazi-1929-narrated-documents',dir='data/instagram/'+id,root='data/instagram';
const read=async p=>JSON.parse((await readFile(p,'utf8')).replace(/^\uFEFF/,''));const maybe=async p=>{try{return await read(p)}catch(e){if(e.code==='ENOENT')return null;throw e}};
const day=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Istanbul',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
if(day!=='2026-11-24')throw Error('Dated replacement expired; do not reuse old narration calendar');
const prior=await maybe(dir+'/publication.json');if(prior?.status==='published_verified'){console.log(JSON.stringify(prior));process.exit(0)}
if(prior?.status==='publishing_unknown')throw Error('Reconcile unknown publication; never blindly retry');
const removal=await read(dir+'/removal-verification.json');if(removal.status!=='removal_verified'||removal.oldMediaId!=='17993774034096988'||Date.now()-Date.parse(removal.checkedAt)>180000)throw Error('Fresh exact-target removal proof required');
if(!(await inspectFinalQuality(dir)).approved)throw Error('Current narrated-document quality review required');
const ep=await read(dir+'/episode.json'),voice=await read(dir+'/voice-source.json');
let manifest=await maybe(dir+'/manifest.json');
if(!manifest){
 const [cover]=await uploadImages(id,[dir+'/cover.jpg']),video=await uploadVideo(id,dir+'/reel.mp4');await copyFile(dir+'/cover.jpg',dir+'/image.jpg');
 const caption=await readFile(dir+'/caption.txt','utf8');if(caption.length>2200)throw Error('Caption too long');
 manifest={id,date:day,account:'ganyan_zekasi',instagramId:'17841441483231653',kind:'historical_reel',mediaType:'REELS',localImage:'image.jpg',imageSha256:cover.sha256,imageUrl:cover.url,localVideo:'reel.mp4',videoSha256:video.sha256,videoUrl:video.url,caption,voice:voice.voice,storySeries:'gazi',storyYear:1929,episodeId:ep.id,sourceUrls:ep.sources,replacesPublicationId:'gazi-photo-story-2026-11-23-family',presentationProfile:'narrated_archival_documents'};
 await writeFile(dir+'/manifest.json',JSON.stringify(manifest,null,2),{flag:'wx'});
}
if(!prior)await publish(id,'Prepare');
for(let i=0;i<12;i++){await publish(id,'Publish');const p=await read(dir+'/publication.json');if(p.status==='published_verified'){
 const ledger=await read(root+'/gazi-series/ledger.json');ledger.episodes=ledger.episodes.filter(e=>e.year!==1929);ledger.episodes.push({year:1929,number:3,horse:'Cap Gris Nez',title:ep.title,format:'narrated_archival_documents',videoPublished:true,status:p.status,publicationId:id,permalink:p.permalink,publishedAt:p.publishedAt,replacedPublicationId:'gazi-photo-story-2026-11-23-family',sourceUrls:ep.sources});await writeFile(root+'/gazi-series/ledger.json',JSON.stringify(ledger,null,2));console.log(JSON.stringify({status:p.status,permalink:p.permalink}));process.exit(0)
 }if(p.status==='publishing_unknown')throw Error('Unknown publication requires reconciliation');await new Promise(r=>setTimeout(r,5000))}
console.log(JSON.stringify({status:'publication_processing'}));
