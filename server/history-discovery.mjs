export function discoveryCaption(caption,episode,rules={}){
 const base=episode.id.replace(/-v\d+$/,'');const spec=rules.episodes?.[episode.id]??rules.episodes?.[base]??{};
 const tags=spec.tags??episode.tags??[];const generic=new Set(['viral','fyp','explore','reels','keşfet','kesfet']);
 if(tags.length<1||tags.length>5||new Set(tags.map(x=>x.toLocaleLowerCase('tr-TR'))).size!==tags.length||tags.some(x=>!/^#[\p{L}\p{N}_]{1,64}$/u.test(x)||generic.has(x.slice(1).toLocaleLowerCase('tr-TR'))))throw Error('History reel needs 1–5 distinct relevant topic tags');
 if(spec.notes){if(spec.notes.length>600||!Array.isArray(episode.sources))throw Error('Invalid curated source note');caption=episode.title+'\n\n'+episode.narration+'\n\n'+spec.notes+'\n\nKaynaklar:\n'+episode.sources.join('\n');}
 const lines=caption.trim().split('\n').filter(x=>!/^\s*(#[\p{L}\p{N}_]+\s*)+$/u.test(x));
 if(spec.lead){if(spec.lead.length>160||spec.lead.includes('\n'))throw Error('Invalid curated caption lead');lines[0]=spec.lead;}
 const result=lines.join('\n').trim()+'\n\n'+tags.join(' ');if(result.length>2200)throw Error('Caption too long');return result;
}
