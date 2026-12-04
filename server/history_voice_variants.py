"""Bounded, package-curated voice direction retries. Never rewrites facts or removes names."""
import copy,hashlib,json
ALLOWED={'label','nameRatePercent','pronunciations','pronunciationIpa'}

def variant_key(episode,variants,renderer_sha):
 return hashlib.sha256(json.dumps({'episode':episode,'variants':variants,'renderer':renderer_sha},sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def select_variant(episode,variants,state,renderer_sha,now_ts):
 if not variants:return copy.deepcopy(episode),{'index':0,'variantKey':variant_key(episode,[],renderer_sha)},None
 if len(variants)>3:raise ValueError('At most three explicitly curated voice directions')
 for variant in variants:
  if set(variant)-ALLOWED:raise ValueError('Voice direction cannot change story facts')
  if not -12<=int(variant.get('nameRatePercent',episode.get('nameRatePercent',-12)))<=5:raise ValueError('Voice rate outside reviewed range')
  for field in ['pronunciations','pronunciationIpa']:
   mapping=variant.get(field,{})
   if not isinstance(mapping,dict) or set(mapping)-set(episode.get('pronunciations',{})):raise ValueError('New or removed story identities are not voice directions')
   if any(not isinstance(v,str) or not 0<len(v)<=80 for v in mapping.values()):raise ValueError('Invalid pronunciation direction')
 key=variant_key(episode,variants,renderer_sha)
 state=state if state.get('variantKey')==key else {'index':0,'variantKey':key,'attempts':[]}
 if state.get('index',0)>=len(variants):return None,state,'curated_voice_directions_exhausted'
 if float(state.get('nextEligibleAt',0))>now_ts:return None,state,'waiting_for_voice_retry_cooldown'
 episode=copy.deepcopy(episode);variant=variants[state.get('index',0)]
 for field in ['nameRatePercent','pronunciationIpa']:
  if field in variant:episode[field]=copy.deepcopy(variant[field])
 episode['pronunciations']={**episode.get('pronunciations',{}),**variant.get('pronunciations',{})}
 return episode,state,None

def failed_variant(state,voice_sha,checker_sha,comparison,now_ts):
 state=copy.deepcopy(state);attempts=state.setdefault('attempts',[])
 attempts.append({'index':state.get('index',0),'voiceSha256':voice_sha,'checkerSha256':checker_sha,'comparison':comparison,'attemptedAt':now_ts})
 state.update(index=state.get('index',0)+1,nextEligibleAt=now_ts+180)
 return state
