const generic=new Set(['viral','fyp','explore','reels','keşfet','kesfet']);
const folded=x=>x.normalize('NFKC').toLocaleLowerCase('tr-TR');
function selection(episode,rules){
 const base=episode.id.replace(/-v\d+$/,'');
 const spec=rules.episodes?.[episode.id]??rules.episodes?.[base]??{};
 const tags=spec.tags??episode.tags??[];
 if(!Array.isArray(tags)||tags.length!==5||tags.some(x=>typeof x!=='string'||!/^#[\p{L}\p{N}_]{1,64}$/u.test(x)||generic.has(folded(x.slice(1))))||new Set(tags.map(folded)).size!==5)throw Error('History reel needs five distinct relevant topic tags: people/horse, venue/race and story topic where applicable');
 return {spec,tags};
}

// Also checks an existing manifest on retries, before any real Publish call.
export function inspectDiscoveryCaption(caption,episode,rules={}){
 const {tags}=selection(episode,rules);
 if(typeof caption!=='string'||caption.length>2200)throw Error('Invalid or oversized prepared history caption');
 const footer=caption.trim().split('\n').at(-1).trim().split(/\s+/);
 if(footer.length!==5||footer.some((x,i)=>x!==tags[i]))throw Error('Prepared history caption must contain the current five curated topic tags');
 const body=caption.trim().split('\n').slice(0,-1).join('\n').replace(/https?:\/\/\S+/g,'');
 if(/(^|\s)#[\p{L}\p{N}_]+/u.test(body))throw Error('Unexpected extra history hashtags outside the curated footer');
 return {version:2,status:'passed',tags,captionLength:caption.length,scope:'Five reviewed episode-specific tags; editorial relevance, not a reach guarantee'};
}

export function discoveryCaption(caption,episode,rules={}){
 const {spec,tags}=selection(episode,rules);
 if(spec.notes){if(spec.notes.length>600||!Array.isArray(episode.sources))throw Error('Invalid curated source note');caption=episode.title+'\n\n'+episode.narration+'\n\n'+spec.notes+'\n\nKaynaklar:\n'+episode.sources.join('\n');}
 const lines=caption.trim().split('\n').filter(x=>!/^\s*(#[\p{L}\p{N}_]+\s*)+$/u.test(x));
 if(spec.lead){if(spec.lead.length>160||spec.lead.includes('\n'))throw Error('Invalid curated caption lead');lines[0]=spec.lead;}
 const result=lines.join('\n').trim()+'\n\n'+tags.join(' ');
 inspectDiscoveryCaption(result,episode,rules);
 return result;
}
