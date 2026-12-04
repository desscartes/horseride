import{readFile}from'node:fs/promises';import{resolve}from'node:path';import{fileURLToPath}from'node:url';
import{auditScopeContent,contentPolicyVersion}from'./daily-scope-content.mjs';
export function assertScopePublication(manifest,snapshot,now=Date.now()){
 if(manifest?.contentPolicyVersion!==contentPolicyVersion||snapshot?.contentPolicyVersion!==contentPolicyVersion)throw Error('Scope content policy revision required');
 if(manifest.previewOnly||snapshot.previewOnly||snapshot.status!=='ready')throw Error('Scope preview or incomplete plan cannot be published');
 if(!manifest.factsSignature||manifest.factsSignature!==snapshot.factsSignature||manifest.date!==snapshot.date||manifest.scope!==snapshot.scope)throw Error('Scope snapshot identity mismatch');
 if(!Number.isFinite(Date.parse(manifest.expiresAt))||Date.parse(manifest.expiresAt)<=now)throw Error('Scope artwork expired');
 if(auditScopeContent(snapshot).status!=='passed')throw Error('Scope contains empty or unverified analysis rows');
 if(manifest.raceCount!==snapshot.rows.length||!snapshot.slides?.length||snapshot.slides.length>10||manifest.images?.length!==snapshot.slides.length||JSON.stringify(snapshot.slides.flat())!==JSON.stringify(snapshot.rows))throw Error('Scope artwork coverage mismatch');
 return {status:'passed',policyVersion:contentPolicyVersion,races:snapshot.rows.length};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{const dir=resolve(process.argv[2]),read=async n=>JSON.parse((await readFile(resolve(dir,n),'utf8')).replace(/^\uFEFF/,''));console.log(JSON.stringify(assertScopePublication(await read('manifest.json'),await read('snapshot.json'))));}catch(e){console.error(e.message);process.exitCode=1;}
}
