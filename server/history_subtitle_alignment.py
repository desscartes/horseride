"""Align exact reviewed script captions to matching offline ASR time ranges."""
import difflib,re

def align_subtitles(text,segments,normalize,duration,max_words=6):
 parts=[s.strip() for s in re.split(r'(?<=[.!?;:])\s+',text) if s.strip()]
 rows=[r for r in segments if r.get('text','').strip()]
 if not parts or not rows:raise ValueError('Speech timing evidence missing')
 if any(float(r['start'])<0 or float(r['end'])<=float(r['start']) or float(r['end'])>duration+.5 for r in rows):raise ValueError('Invalid speech timing evidence')
 if any(float(b['start'])<float(a['end'])-.1 for a,b in zip(rows,rows[1:])):raise ValueError('Overlapping speech evidence')
 def score(a,b):return difflib.SequenceMatcher(None,normalize(a),normalize(b),autojunk=False).ratio()
 n,m=len(parts),len(rows);dp={(0,0):(0,[])}
 for i in range(n):
  for j in range(m):
   if (i,j) not in dp:continue
   previous,path=dp[i,j]
   # Whisper can return multiple spoken sentences in one long segment.
   # Keep the same evidence, .72 similarity gate and interpolation disclosure.
   # Permit the exact contiguous script block; do not invent new timing anchors.
   for x in range(1,min(12,n-i)+1):
    expected=' '.join(parts[i:i+x])
    for y in range(1,min(3,m-j)+1):
     heard=' '.join(r['text'] for r in rows[j:j+y]);similarity=score(expected,heard)
     if similarity<.72:continue
     value=previous+len(normalize(expected))*similarity-3*(x+y-2)
     key=(i+x,j+y)
     if key not in dp or value>dp[key][0]:dp[key]=(value,path+[{'start':float(rows[j]['start']),'end':float(rows[j+y-1]['end']),'text':expected,'similarity':round(similarity,4)}])
 if (n,m) not in dp:raise ValueError('Script cannot be aligned to speech without guessing')
 groups=dp[n,m][1];subtitles=[]
 for g in groups:
  words=g['text'].split()
  for k in range(0,len(words),max_words):
   subtitles.append({'start':g['start']+(g['end']-g['start'])*k/len(words),'end':g['start']+(g['end']-g['start'])*min(k+max_words,len(words))/len(words),'text':' '.join(words[k:k+max_words])})
 return {'status':'aligned_to_voice_segments','groups':groups,'subtitles':subtitles,'minimumSimilarity':min(g['similarity'] for g in groups),'limitations':'Times follow offline ASR sentence groups; interpolated within each matched group, not phoneme-level forced alignment.'}
