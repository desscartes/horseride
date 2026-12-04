export function excludedShots(context,rules){
 const bad=[];
 for(const shot of context.timeline??[]){const sha=context.assets?.[shot.asset]?.sha256;const start=Number(shot.sourceStart),end=start+Number(shot.end)-Number(shot.start);
 for(const rule of rules.exclusions??[])if(sha===rule.sourceSha256&&start<rule.end&&end>rule.start)bad.push({asset:shot.asset,start,end,reason:rule.reason});}
 return bad;
}
