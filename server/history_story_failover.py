"""A failed exact candidate is held; new source/voice versions may be evaluated again."""
def reject_selection(selection,*,day,directory,episode_id,fingerprint,reason):
 if selection.get('day')!=day or selection.get('packageDirectory')!=directory or selection.get('episodeId')!=episode_id:return None
 rejected=dict(selection.get('rejectedCandidates',{}));rejected[episode_id]={**reason,'candidateFingerprint':fingerprint}
 return {'day':day,'rejectedCandidates':rejected}
