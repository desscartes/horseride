"""Narrated archive-document edit; never labels document pans as live-action footage."""
from pathlib import Path
import sys,json,math,subprocess,hashlib,wave,re
WORK=Path(__file__).resolve().parent
sys.path.insert(0,'D:/Apps/HorseRide/review-tools')
import pymupdf
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter
from PIL import ImageEnhance
import imageio_ffmpeg,numpy as np
APP=Path('D:/Apps/HorseRide');sys.path.insert(0,str(APP/'server'))
from history_subtitle_alignment import align_subtitles
import importlib.util
spec=importlib.util.spec_from_file_location('speech',APP/'server/local-speech-review.py');speech=importlib.util.module_from_spec(spec);spec.loader.exec_module(speech)
D=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else APP/'data/instagram/history-daily-2026-11-23-gazi-1929-narrated-documents'
D.relative_to((APP/'data/instagram').resolve())
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
plan=read(D/'documentary-plan.json');ep=read(D/'episode.json');audit=read(D/'voice-speech-review.json');cmp=audit['comparison']
assert audit['inputSha256']==sha(D/'narration.wav')
assert not cmp['differences'] and not cmp['criticalNameWarnings'] and not cmp['unexpectedRepeatedPhrases'] and cmp['wordSequenceAgreement']>=.85,cmp
with wave.open(str(D/'narration.wav')) as w:duration=w.getnframes()/w.getframerate()
normalize=lambda text:speech.fold(' '.join(speech.norm(speech.spoken_text(text,ep['pronunciations']))))
alignment=align_subtitles(ep['narration'],audit['segments'],normalize,duration)
(D/'subtitle-alignment.json').write_text(json.dumps(alignment,ensure_ascii=False,indent=2),encoding='utf-8')
doc=pymupdf.open(D/plan['sourcePdf']);p=doc[plan['sourcePageIndex']]
def pdfimage(box,page=None):
 page=p if page is None else page
 pix=page.get_pixmap(matrix=pymupdf.Matrix(3,3),clip=pymupdf.Rect(*box));return Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
masthead=pdfimage(plan['crops']['masthead'],doc[plan.get('mastheadPageIndex',0)])
article=pdfimage(plan['crops']['article']);headline=pdfimage(plan['crops']['headline']);result=pdfimage(plan['crops']['result'],doc[plan.get('imagePages',{}).get('result',plan['sourcePageIndex'])])
W,H=720,1280;FPS=24;BG='#12232c';CREAM='#f1e7d1';GOLD='#ddba7d';WHITE='#faf4e8'
paper_background=ImageEnhance.Brightness(ImageOps.fit(article,(W+240,H+240)).filter(ImageFilter.GaussianBlur(3.0))).enhance(.50)
fonts={}
def font(size,bold=False,serif=False):
 key=(size,bold,serif)
 if key not in fonts:fonts[key]=ImageFont.truetype('C:/Windows/Fonts/'+('georgiab.ttf' if serif else 'segoeuib.ttf' if bold else 'segoeui.ttf'),size)
 return fonts[key]
def lines(draw,s,width,size=32,bold=False):
 out=['']
 for word in s.split():
  trial=(out[-1]+' '+word).strip()
  if draw.textlength(trial,font=font(size,bold))>width and out[-1]:out.append(word)
  else:out[-1]=trial
 return out
def plate(title,image=None,body=None,quote=False,credit=plan['sourceCredit']):
 im=Image.new('RGBA',(W,H),(0,0,0,0));draw=ImageDraw.Draw(im)
 # Actual source document continuously scrolls behind the editorial overlay.
 # The modern overlay is visibly separate from the historical document.
 draw.rectangle((0,0,W,315),fill=(12,27,35,228))
 draw.rectangle((0,996,W,H),fill=(12,27,35,220))
 draw.text((44,55),'GAZİ ARŞİVİ  /  '+str(ep['year']),font=font(22,True),fill=GOLD)
 draw.line((44,102,676,102),fill=GOLD,width=2)
 draw.multiline_text((44,140),title,font=font(43,serif=True),fill=WHITE,spacing=10)
 if image:
  panel=ImageOps.contain(image,(626,670));x=(W-panel.width)//2;y=370+(670-panel.height)//2
  draw.rectangle((x-9,y-9,x+panel.width+9,y+panel.height+9),fill=CREAM)
  im.paste(panel,(x,y))
 if body:
  count=sum(len(lines(draw,item,530,36,True)) for item in body)
  bottom=min(985,448+count*57+len(body)*24+25)
  draw.rounded_rectangle((44,405,676,bottom),radius=9,fill=CREAM)
  y=448
  for item in body:
   for line in lines(draw,item,530,36,True):
    draw.text((82,y),line,font=font(36,True),fill='#23323b');y+=57
   y+=24
 draw.rectangle((25,1007,695,1042),fill=BG)
 draw.text((44,1015),credit,font=font(18),fill='#b8c4c8')
 return im
images={'masthead':masthead,'article':article,'headline':headline,'result':result}
plates=[plate(scene['title'],image=images.get(scene.get('image')),body=scene.get('body'),credit=scene.get('credit',plan['sourceCredit'])) for scene in plan['scenes']]
for i,im in enumerate(plates):
 preview=paper_background.crop((120,120,120+W,120+H)).convert('RGBA');preview.alpha_composite(im)
 preview.convert('RGB').save(D/f'document-scene-{i}.jpg',quality=95,subsampling=0)
# Scene switches follow actual ASR-aligned sentence groups, not an arbitrary card timer.
needles=[s['cue'] for s in plan['scenes']]
starts=[]
for needle in needles:
 matches=[]
 for group in alignment['groups']:
  normalized=normalize(group['text']);position=normalized.find(normalize(needle))
  if position>=0:
   fraction=len(normalized[:position].split())/max(1,len(normalized.split()))
   matches.append(group['start']+(group['end']-group['start'])*fraction)
 if not matches:raise ValueError('Missing voice timing for scene '+needle)
 starts.append(min(matches))
starts[0]=0
assert all(b>a for a,b in zip(starts,starts[1:])),starts
timeline=[{'start':a,'end':starts[i+1] if i+1<len(starts) else duration,'scene':i,'document':plan['scenes'][i]['credit'],'presentation':'source-grounded document pan / modern attributed factual layout; not live action'} for i,a in enumerate(starts)]
(D/'document-timeline.json').write_text(json.dumps(timeline,ensure_ascii=False,indent=2),encoding='utf-8')
ff=imageio_ffmpeg.get_ffmpeg_exe();log=(D/'document-render.log').open('w',encoding='utf-8');target=D/'reel.rendering.mp4'
command=[ff,'-hide_banner','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-i',str(D/'narration.wav'),'-map','0:v','-map','1:a','-t',str(duration),'-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',str(target)]
proc=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=log)
subs=alignment['subtitles'];subindex=0;scene=0;prev=None
for n in range(math.ceil(duration*FPS)):
 t=n/FPS
 while scene+1<len(starts) and t>=starts[scene+1]:scene+=1
 local=t-starts[scene];span=max(.01,timeline[scene]['end']-starts[scene]);progress=local/span
 # Continuous slow camera drift over paper; this is deliberately not classified as live footage.
 x=round(220*t/duration);y=round(235*(1-t/duration))
 current=paper_background.crop((x,y,x+W,y+H)).convert('RGBA')
 overlay=plates[scene]
 if scene and local<.22:overlay=Image.blend(plates[scene-1],overlay,local/.22)
 current.alpha_composite(overlay);current=current.convert('RGB')
 draw=ImageDraw.Draw(current)
 while subindex+1<len(subs) and t>=subs[subindex]['end']:subindex+=1
 sub=subs[subindex]
 if sub['start']<=t<sub['end']:
  wrapped=lines(draw,sub['text'],605,33,True);height=len(wrapped)*45+28;top=1165-height
  draw.rounded_rectangle((32,top,688,1180),radius=10,fill='#0c171e')
  for k,line in enumerate(wrapped):
   width=draw.textlength(line,font=font(33,True));draw.text(((W-width)/2,top+12+45*k),line,font=font(33,True),fill=WHITE)
 # Small, accurate medium label; no claim that document motion is a historical film.
 draw.text((44,1220),'Anlatımlı arşiv belgeleri · @ganyan_zekasi',font=font(18),fill=GOLD)
 proc.stdin.write(current.tobytes())
proc.stdin.close();code=proc.wait(timeout=240);log.close()
if code:raise RuntimeError('FFmpeg document edit failed')
target.replace(D/'reel.mp4')
proof={'profile':'verified_gazi_documents','year':ep['year'],'duration':duration,'voiceSha256':sha(D/'narration.wav'),'videoSha256':sha(D/'reel.mp4'),'narrationSha256':sha(D/'narration.txt'),'rendererSha256':sha(Path(__file__)),'planSha256':sha(D/'documentary-plan.json'),'sourcePdfSha256':sha(D/plan['sourcePdf']),'memoirPdfSha256':sha(D/plan.get('secondarySourcePdf','source-sait-akson.pdf')),'sceneCount':len(plates),'liveActionClaimed':False,'musicUsed':False,'quotesFromMemoirWordCount':0,'foreignYearRacingImagesUsed':False,'subtitlesAlignedToVoice':True,'humanListeningClaimed':False,'status':'rendered_pending_video_audit_and_visual_review'}
(D/'documentary-render-report.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'status':'rendered','duration':duration,'video':str(D/'reel.mp4')},ensure_ascii=False))
