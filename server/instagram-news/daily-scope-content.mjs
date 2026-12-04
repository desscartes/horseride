export const contentPolicyVersion=2;
const finite=v=>v!==null&&v!==undefined&&v!==''&&Number.isFinite(Number(v));
export function raceContentIssue(row){
 if(row?.mode==='model'){
  const horses=row.horses||[];
  return horses.length>=2&&horses.every((h,i)=>Number(h.rank)===i+1&&finite(h.no)&&Number(h.no)>0&&String(h.name||'').trim())&&new Set(horses.map(h=>Number(h.no))).size===horses.length?null:'model_summary_incomplete';
 }
 if(row?.mode==='past_form'){
  const f=row.first,active=Number(row.activeRunners),compared=Number(row.comparableRunners);
  return row.informative===true&&String(f?.name||'').trim()&&finite(f?.starts)&&Number(f.starts)>=4&&finite(f?.top3)&&Number(f.top3)>0&&Number(f.top3)<=Number(f.starts)&&active>=2&&compared>=2&&compared>=Math.ceil(active/2)?null:'insufficient_comparable_history';
 }
 return 'no_verified_analysis';
}
export function auditScopeContent(plan){
 if(!Array.isArray(plan?.rows)||!plan.rows.length)return {policyVersion:contentPolicyVersion,status:'unverifiable',publishedRows:0,issueCount:1,issues:[{reason:'published_snapshot_missing'}]};
 const issues=plan.rows.flatMap(r=>{const reason=raceContentIssue(r);return reason?[{city:r.city,raceNo:r.raceNo,mode:r.mode,reason}]:[]});
 return {policyVersion:contentPolicyVersion,status:issues.length?'needs_review':'passed',coverageComplete:plan.contentComplete!==false&&issues.length===0,excluded:plan.excluded||[],publishedRows:plan.rows.length,issueCount:issues.length,issues};
}
export function selectUsefulRows(rows){
 const excluded=[],selected=[];
 for(const row of rows){const reason=raceContentIssue(row);if(reason)excluded.push({city:row.city,raceNo:row.raceNo,country:row.country,mode:row.mode,reason});else selected.push(row)}
 selected.sort((a,b)=>(a.mode==='model'?0:1)-(b.mode==='model'?0:1)||a.startAt.localeCompare(b.startAt)||a.city.localeCompare(b.city,'tr')||a.raceNo-b.raceNo);
 return {rows:selected,excluded};
}
