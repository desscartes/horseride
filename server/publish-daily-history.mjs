import{discoveryCaption}from'./history-discovery.mjs';
import{readFile,writeFile,copyFile,open,unlink,readdir}from'node:fs/promises';import{createHash}from'node:crypto';import{execFile}from'node:child_process';import{promisify}from'node:util';
import{instagramOwnerActive,instagramProcessIdentity}from'./instagram-owner.mjs';import{readPublicationCadence}from'./instagram-news/cadence.mjs';import{uploadImages,uploadVideo,publish}from'./instagram-agent-io.mjs';import{recordHistoryMotion}from'./history-diversity.mjs';
import{authorizedReplacement}from'./history-replacement-policy.mjs';
import{inspectFinalQuality}from'./history-final-quality.mjs';
const id=process.argv[2];if(!/^history-daily-\d{4}-\d{2}-\d{2}-[a-z0-9-]+$/.test(id))throw Error('Invalid publication id');
const root='data/instagram',dir=root+'/'+id,read=async p=>JSON.parse((await readFile(p,'utf8')).replace(/^\uFEFF/,'')),hash=async p=>createHash('sha256').update(await readFile(p)).digest('hex');const maybe=async p=>{try{return await read(p)}catch(e){if(e.code==='ENOENT')return null;throw e}};
const day=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Istanbul',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());if(!id.startsWith('history-daily-'+day+'-'))throw Error('Wrong local day');
const policy=await read(root+'/daily-history-policy.json');if(!policy.enabled||!policy.autoPublish)throw Error('Daily publication disabled');
// Per-publication local release time; no change to daily limits or quality gates.
const release=await maybe(dir+'/release-schedule.json');
if(release){
 if(release.day!==day||release.publicationId!==id||!Number.isFinite(Date.parse(release.notBefore)))throw Error('Invalid historical release schedule');
 if(Date.now()<Date.parse(release.notBefore)){await writeFile(dir+'/publication-wait.json',JSON.stringify({status:'waiting_for_scheduled_release',notBefore:release.notBefore,day,id},null,2));console.log(JSON.stringify({status:'waiting_for_scheduled_release',notBefore:release.notBefore}));process.exit(0)}
}
const qa=await read(dir+'/local-video-review.json'),context=await read(dir+'/context-review.json'),story=await read(dir+'/context-manifest.json'),voice=await read(dir+'/voice-source.json'),speech=await read(dir+'/local-speech-review.json'),episode=await read(dir+'/episode.json');
if(!(await inspectFinalQuality(dir)).approved)throw Error('Final story, voice, pronunciation and visual review is missing, stale, or not approved');
const selected=await read(root+'/history-days/'+day+'-autonomous.json'),pack=await read(root+'/'+selected.packageDirectory+'/story-package.json');if(!pack.sourceReviewed||pack.id!==episode.id)throw Error('No curated source package');
await promisify(execFile)('D:/Apps/HorseRide/.venv/Scripts/python.exe',['D:/Apps/HorseRide/server/history-story-review.py','--directory',dir,'--package',root+'/'+selected.packageDirectory],{windowsHide:true,timeout:30000});
const editorial=await read(dir+'/story-review.json');if(editorial.status!=='story_rules_passed'||editorial.episodeSha256!==await hash(dir+'/episode.json')||editorial.packageSha256!==await hash(root+'/'+selected.packageDirectory+'/story-package.json'))throw Error('Narrative specificity/source review failed');
const sha=await hash(dir+'/reel.mp4');if(qa.hashes?.videoSha256!==sha||context.videoSha256!==sha||speech.inputSha256!==sha||story.videoSha256!==sha)throw Error('Stale quality review');
if(context.status!=='context_passed'||context.manifestSha256!==await hash(dir+'/context-manifest.json')||qa.rejectionReasons?.length||qa.frames.blackFraction>0||qa.audio.clippedFraction>.001||qa.audio.longestSilenceSeconds>.8)throw Error('Video/audio/context check failed');
if(qa.speech?.status==='failed'||speech.comparison.differences.length||speech.comparison.criticalNameWarnings.length||speech.comparison.unexpectedRepeatedPhrases.length)throw Error('Speech check failed');
if(story.voiceSha256!==await hash(dir+'/narration.wav')||story.narrationSha256!==await hash(dir+'/narration.txt')||voice.voice.day!==day)throw Error('Changed narration/day');
const prior=await maybe(dir+'/publication.json');if(prior?.status==='published_verified'){console.log(JSON.stringify(prior));process.exit(0)}if(prior?.status==='publishing_unknown')throw Error('Unknown publication must be reconciled, never reposted');
for(const e of await readdir(root,{withFileTypes:true})){if(!e.isDirectory()||e.name===id)continue;const m=await maybe(root+'/'+e.name+'/manifest.json'),p=await maybe(root+'/'+e.name+'/publication.json');if(m?.kind==='historical_reel'&&m.date===day&&p?.status==='published_verified')throw Error('Daily historical video already published')}
const config=await read(root+'/agent-config.json');if(!config.enabled)throw Error('Account publishing disabled');const cadence=await readPublicationCadence(root,day,new Date().toISOString(),{...config,maxFeedPostsPerDay:Number(config.extraFeedAllowance?.date===day&&config.extraFeedAllowance?.publicationIds?.includes(id)&&config.extraFeedAllowance?.maxFeedPostsPerDay===4?4:(config.maxFeedPostsPerDay||3)),minFeedGapMinutes:policy.minFeedGapMinutes??15});
const replacement=await maybe(root+'/history-replacement-request.json'),oldReplacement=replacement?.oldPublicationId&&/^[a-z0-9-]+$/.test(replacement.oldPublicationId)?await maybe(root+'/'+replacement.oldPublicationId+'/publication.json'):null;
if(replacement?.newPublicationId===id&&replacement.mediaUploadAuthorization!=='explicitly_approved')throw Error('Explicit GitHub media-transfer approval is pending for this replacement; no upload permitted');
if(!cadence.due){await writeFile(dir+'/publication-wait.json',JSON.stringify(cadence,null,2));console.log(JSON.stringify(cadence));process.exit(0)}
const owner=await maybe(root+'/agent.lock');if(owner&&instagramOwnerActive(owner)){console.log('{"status":"publisher_busy"}');process.exit(0)}if(owner)await unlink(root+'/agent.lock');const lock=await open(root+'/agent.lock','wx');await lock.writeFile(JSON.stringify({pid:process.pid,startedAt:instagramProcessIdentity(process.pid)?.start}));await lock.close();
try{
const existing=await maybe(dir+'/manifest.json');if(!existing){
await promisify(execFile)('D:/Apps/HorseRide/.venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe',['-v','error','-y','-ss','0.5','-i',dir+'/reel.mp4','-frames:v','1',dir+'/cover.jpg'],{windowsHide:true,timeout:30000});
const [cover]=await uploadImages(id,[dir+'/cover.jpg']),movie=await uploadVideo(id,dir+'/reel.mp4');await copyFile(dir+'/cover.jpg',dir+'/image.jpg');
const rawCaption=episode.title+'\n\n'+episode.narration+'\n\n'+pack.captionNotes+'\n\nKaynaklar:\n'+episode.sources.join('\n')+'\n\n'+episode.tags.join(' ');const discovery=JSON.parse((await readFile('data/instagram/history-discovery.json','utf8')).replace(/^\uFEFF/,''));const caption=discoveryCaption(rawCaption,episode,discovery);
await writeFile(dir+'/manifest.json',JSON.stringify({id,episodeId:pack.id,date:day,account:'ganyan_zekasi',instagramId:'17841441483231653',kind:'historical_reel',mediaType:'REELS',localImage:'image.jpg',imageSha256:cover.sha256,imageUrl:cover.url,localVideo:'reel.mp4',videoSha256:movie.sha256,videoUrl:movie.url,caption,sourceUrls:episode.sources,rendererVersion:'daily-source-grounded-archive-v1',storySeries:pack.series,storyYear:pack.asset.year,voice:voice.voice},null,2),{flag:'wx'});}
await writeFile(dir+'/release-checked-rules.json',JSON.stringify({status:'passed_checked_rules',videoSha256:sha,context:context.status,speechWordAgreement:speech.comparison.wordSequenceAgreement,method:'Curated facts/licences + checksum-bound timeline + native voice calendar + decoded media/silence/clipping + offline ASR + repeat/still rules',limitations:'Not autonomous web fact verification or a guarantee of perfect aesthetics/phonetics',requestedDailyAutoPublication:true},null,2));
if(!prior)await publish(id,'Prepare');let receipt;
for(let n=0;n<15;n++){await publish(id,'Publish');receipt=await read(dir+'/publication.json');if(['published_verified','publishing_unknown'].includes(receipt.status))break;await new Promise(r=>setTimeout(r,5000))}
if(receipt?.status==='published_verified'){
if(authorizedReplacement(replacement,oldReplacement,{day,id,sha}))await writeFile(root+'/history-replacement-request.json',JSON.stringify({...replacement,status:'published_verified',url:receipt.permalink,mediaId:receipt.mediaId},null,2));
await recordHistoryMotion(pack.id,Object.values(pack.assets||{archive:pack.asset}).map(a=>({sourceId:a.source,sha256:a.sha256})),receipt.permalink);
if(pack.series==='gazi'){const series=await read(root+'/gazi-series/ledger.json');if(!series.episodes.some(e=>e.year===pack.asset.year&&e.status==='published_verified')){series.episodes.push({year:pack.asset.year,status:receipt.status,permalink:receipt.permalink,publishedAt:receipt.publishedAt,publicationId:id,sourceUrls:episode.sources});await writeFile(root+'/gazi-series/ledger.json',JSON.stringify(series,null,2))}}
await writeFile(root+'/history-status.json',JSON.stringify({day,status:receipt.status,url:receipt.permalink,episode:pack.id,codexRequired:false,rendererVersion:'daily-source-grounded-archive-v1',finishedAt:new Date().toISOString()},null,2));}
console.log(JSON.stringify({status:receipt?.status,url:receipt?.permalink}));
}finally{if((await maybe(root+'/agent.lock'))?.pid===process.pid)await unlink(root+'/agent.lock')}
