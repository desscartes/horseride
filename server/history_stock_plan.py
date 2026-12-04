"""Deterministic seven-day source reservations; never manufacture editorial approval."""
import datetime

def asset_hashes(package):
 return {a.get('sha256') for a in package.get('assets',{'archive':package.get('asset',{})}).values() if a.get('sha256')}

def reserve_sources(today,packages,used_ids=(),used_hashes=(),next_gazi_year=1927,preferences=None,horizon=7):
 used_ids=set(used_ids);used_hashes=set(used_hashes);rows=[]
 for offset in range(1,horizon+1):
  required_year=next_gazi_year
  date=today+datetime.timedelta(days=offset);day=date.isoformat();gazi=date.weekday()==4
  candidates=[p for p in packages if p.get('sourceReviewed') and p.get('id') not in used_ids and not asset_hashes(p)&used_hashes and p.get('earliestDay','0000')<=day and ((p.get('series')=='gazi' and p.get('asset',{}).get('year')==next_gazi_year) if gazi else p.get('series')!='gazi')]
  # A preferred future date is a reservation; overdue reviewed stock remains usable.
  candidates=[p for p in candidates if gazi or not p.get('preferredDay') or p['preferredDay']<=day]
  candidates.sort(key=lambda p:(0 if p.get('directory')==(preferences or {}).get(day) else 1,0 if p.get('preferredDay')==day else 1,p.get('preferredDay','9999'),p.get('id','')))
  package=candidates[0] if candidates else None
  if package:
   used_ids.add(package['id']);used_hashes.update(asset_hashes(package))

  if gazi:next_gazi_year+=1
  rows.append({'day':day,'package':package,'series':'gazi' if gazi else 'world','requiredYear':required_year if gazi else None})
 return rows
