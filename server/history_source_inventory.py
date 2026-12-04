"""Distinct, unused source inventory; pronunciation revisions are not extra stories."""
def hashes(recipe):
 p=recipe.get('package',{});return {a['sha256'] for a in p.get('assets',{'archive':p.get('asset',{})}).values() if a.get('sha256')}
def unique_unused_recipes(recipes,used_ids,used_hashes):
 seen_hashes=set(used_hashes);seen_events=set();selected=[]
 for r in reversed(recipes):
  ep=r.get('episode',{});p=r.get('package',{});event=p.get('eventKey') or ep.get('id');asset_hashes=hashes(r)
  if ep.get('id') in used_ids or asset_hashes & seen_hashes or event in seen_events:continue
  selected.append(r);seen_hashes.update(asset_hashes);seen_events.add(event)
 return selected
