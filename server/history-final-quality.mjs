import{excludedShots}from'./history-visual-exclusions.mjs';
import{createHash}from'node:crypto';import{readFile}from'node:fs/promises';import{resolve}from'node:path';import{fileURLToPath}from'node:url';
const REQUIRED_REVIEWS=['storyReviewed','voiceReviewed','audioReviewed','pronunciationReviewed','visualReviewed'];
const BASELINE_SHA256='e1762d775ac829364c746086086dbbdada5518d38853f73035171b9195881730';
const REQUIRED_VISUAL_REVIEWS=['continuousMotionReviewed','eventMatchReviewed','noRepeatedFootageReviewed','sourceRightsReviewed','captionsReviewed'];
export function finalQualityApproved(approval,actual){
 if(approval?.presentationProfile==='verified_gazi_documents')return approval.status==='approved'&&approval.videoSha256===actual.videoSha256&&approval.voiceSha256===actual.voiceSha256&&approval.narrationSha256===actual.narrationSha256&&approval.baseline==='gazi-1929-narrated-documents'&&approval.baselineSha256==='9c75f35a6d6a5e0023532d92b47088dfd2a8f664113ec607adbc03f4825e4c02'&&approval.continuousMotionReviewed===false&&[...REQUIRED_REVIEWS,'narratedDocumentaryReviewed','yearFocusReviewed','narrationSyncReviewed','documentSourcesReviewed','sourceRightsReviewed','captionsReviewed'].every(k=>approval[k]===true)&&approval.reviewer==='local-gazi-documents-v1'&&Number.isFinite(Date.parse(approval.reviewedAt));
 const docs=approval?.presentationProfile==='narrated_archival_documents';
 if(approval?.presentationProfile&&!docs)return false;
 const visuals=docs?['narratedDocumentaryReviewed','yearFocusReviewed','narrationSyncReviewed','documentSourcesReviewed','sourceRightsReviewed','captionsReviewed']:REQUIRED_VISUAL_REVIEWS;
 const directed=!docs||(approval.userDirectionId==='gazi-1929-documents-20261123'&&/^[a-f0-9]{64}$/.test(approval.userDirectionSha256||'')&&approval.continuousMotionReviewed===false);
 return directed&&approval?.status==='approved'&&approval.videoSha256===actual.videoSha256&&approval.voiceSha256===actual.voiceSha256&&approval.narrationSha256===actual.narrationSha256&&approval.baseline==='fio-rito-visual-v7-native-v6'&&approval.baselineSha256===BASELINE_SHA256&&[...REQUIRED_REVIEWS,...visuals].every(key=>approval[key]===true)&&typeof approval.reviewer==='string'&&approval.reviewer.trim().length>0&&Number.isFinite(Date.parse(approval.reviewedAt));
}
export async function inspectFinalQuality(directory){
 const hash=async name=>createHash('sha256').update(await readFile(resolve(directory,name))).digest('hex');
 try{
  const approval=JSON.parse((await readFile(resolve(directory,'final-quality-approval.json'),'utf8')).replace(/^\uFEFF/,''));
  if(approval.presentationProfile==='verified_gazi_documents'){
   const sourcePlan=JSON.parse(await readFile(resolve(directory,'documentary-plan.json'),'utf8'));
   for(const f of [sourcePlan.sourcePdf,sourcePlan.secondarySourcePdf??'source-sait-akson.pdf'])if(typeof f!=='string'||!/^[a-zA-Z0-9_.-]+\.pdf$/.test(f))return{approved:false,reason:'invalid_gazi_source_filename'};
   for(const [file,key]of [['documentary-plan.json','planSha256'],['historical-source-review.json','sourceReviewSha256'],['editorial-visual-review.json','visualReviewSha256'],[sourcePlan.sourcePdf,'sourcePdfSha256'],[sourcePlan.secondarySourcePdf??'source-sait-akson.pdf','memoirPdfSha256']])if(await hash(file)!==approval[key])return{approved:false,reason:'changed_gazi_document_proof'};
   for(const [file,key]of [['review-gazi-source-documents.py','reviewerSha256'],['render-gazi-source-documents.py','rendererSha256']])if(createHash('sha256').update(await readFile(new URL('./'+file,import.meta.url))).digest('hex')!==approval[key])return{approved:false,reason:'changed_gazi_document_checker'};
   const policyBytes=await readFile(new URL('../data/instagram/local-speech-policy.json',import.meta.url));const policy=JSON.parse(policyBytes.toString('utf8').replace(/^\uFEFF/,''));
   if(!['small','large-v3-turbo'].includes(policy.model))return{approved:false,reason:'unsupported_gazi_speech_policy'};
   const speechSignature=createHash('sha256').update(Buffer.concat([await readFile(new URL('./local-speech-review.py',import.meta.url)),await readFile(new URL('./history_speech_policy.py',import.meta.url)),policyBytes,await readFile(new URL('../review-models/faster-whisper-'+policy.model+'/verified-local-model.json',import.meta.url))])).digest('hex');if(speechSignature!==approval.speechCheckerSha256)return{approved:false,reason:'stale_gazi_speech_checker'};
   const plan=JSON.parse(await readFile(resolve(directory,'documentary-plan.json'),'utf8'));if(!/^history-daily-\d{4}-\d{2}-\d{2}-gazi-\d{4}-narrated-documents$/.test(plan.publicationId)||!resolve(directory).endsWith(plan.publicationId))return{approved:false,reason:'invalid_gazi_document_scope'};
  }
  if(approval.presentationProfile==='narrated_archival_documents'){
   const directionBytes=await readFile(resolve(directory,'user-direction.json'));const direction=JSON.parse(directionBytes.toString('utf8').replace(/^\uFEFF/,''));
   if(direction.id!=='gazi-1929-documents-20261123'||!['history-daily-2026-11-23-gazi-1929-narrated-documents','history-daily-2026-11-24-gazi-1929-narrated-documents'].includes(direction.publicationId)||direction.requestedYear!==1929||!direction.narrationRequired||!resolve(directory).endsWith(direction.publicationId))return{approved:false,reason:'document_profile_not_authorized_for_this_episode'};
   if(approval.userDirectionSha256!==createHash('sha256').update(directionBytes).digest('hex'))return{approved:false,reason:'changed_document_direction'};
   if(approval.reviewer!=='local-year-documentary-review-v1'||approval.reviewerSha256!==createHash('sha256').update(await readFile(new URL('./review-year-documentary.py',import.meta.url))).digest('hex'))return{approved:false,reason:'stale_document_reviewer'};
   for(const [file,key]of [['source-milliyet-1929-06-22.pdf','sourcePdfSha256'],['source-sait-akson.pdf','memoirPdfSha256']])if(await hash(file)!==approval[key])return{approved:false,reason:'changed_document_source'};
  }
  if(String(approval.reviewer||'').startsWith('local-final-review-agent-')){const context=JSON.parse(await readFile(resolve(directory,'context-manifest.json'),'utf8'));const exclusions=JSON.parse(await readFile(new URL('../data/instagram/history-visual-exclusions.json',import.meta.url),'utf8'));const excluded=excludedShots(context,exclusions);if(excluded.length)return{approved:false,reason:'manually_rejected_source_range',excluded};const reviewerHash=createHash('sha256').update(await readFile(new URL('./history-final-review-agent.py',import.meta.url))).digest('hex');if(approval.reviewerSha256!==reviewerHash)return{approved:false,reason:'stale_automated_reviewer'};
   const policyBytes=await readFile(new URL('../data/instagram/local-speech-policy.json',import.meta.url));const policy=JSON.parse(policyBytes.toString('utf8').replace(/^\uFEFF/,''));
   if(!['small','large-v3-turbo'].includes(policy.model))return{approved:false,reason:'unsupported_speech_checker_policy'};
   const speechBytes=await readFile(new URL('./local-speech-review.py',import.meta.url)),helperBytes=await readFile(new URL('./history_speech_policy.py',import.meta.url)),proofBytes=await readFile(new URL('../review-models/faster-whisper-'+policy.model+'/verified-local-model.json',import.meta.url));
   const speechChecker=createHash('sha256').update(Buffer.concat([speechBytes,helperBytes,policyBytes,proofBytes])).digest('hex');
   if(approval.speechCheckerSha256!==speechChecker)return{approved:false,reason:'stale_automated_speech_checker'};
   const videoChecker=createHash('sha256').update(Buffer.concat([await readFile(new URL('./local-video-review.py',import.meta.url)),Buffer.from(speechChecker,'hex')])).digest('hex');
   if(approval.videoCheckerSha256!==videoChecker)return{approved:false,reason:'stale_automated_video_checker'};
  }
  const actual={videoSha256:await hash('reel.mp4'),voiceSha256:await hash('narration.wav'),narrationSha256:await hash('narration.txt')};
  return{approved:finalQualityApproved(approval,actual),actual};
 }catch(error){
  if(error.code==='ENOENT'||error instanceof SyntaxError)return{approved:false,reason:'missing_or_invalid_review_artifact'};
  throw error;
 }
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const directory=process.argv[2];if(!directory){console.error('Review directory required');process.exitCode=2}else{
  const result=await inspectFinalQuality(directory);console.log(JSON.stringify(result));if(!result.approved)process.exitCode=2;
 }
}
