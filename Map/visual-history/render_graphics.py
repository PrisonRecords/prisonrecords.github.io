"""Render the exact labeled data and editorial panels in story.json.
Requires Pillow; use system fonts or set PRISONRECORDS_FONT_DIR.
No photos, generated faces, or inferred links are required.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import os,json,math,sys
HERE=Path(__file__).resolve().parent
INPUT=Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'story.json'
OUT=Path(sys.argv[2]) if len(sys.argv)>2 else HERE/'assets'
OUT.mkdir(parents=True,exist_ok=True)
STORY=json.loads(INPUT.read_text(encoding='utf8'))
W,H=1600,1040
INK='#fff7ef'; MUTED='#e5c4c0'; ACCENT='#ff605d'; GOLD='#f1cb8c'
LINE='#71403e'; PANEL='#311b1c'; PALE='#ddc4bd'
fontdir=Path(os.environ.get('PRISONRECORDS_FONT_DIR',r'C:\Windows\Fonts'))
def f(size,bold=False):
 names=['segoeuib.ttf','arialbd.ttf','DejaVuSans-Bold.ttf'] if bold else ['segoeui.ttf','arial.ttf','DejaVuSans.ttf']
 for name in names:
  try:return ImageFont.truetype(str(fontdir/name),size)
  except OSError:
   try:return ImageFont.truetype(name,size)
   except OSError:pass
 raise RuntimeError('Set PRISONRECORDS_FONT_DIR to a Unicode font directory')
def width(d,t,font):return d.textlength(t,font=font)
def wrap(d,t,font,mw):
 lines=[]
 for para in str(t).split('\n'):
  line=''
  for word in para.split():
   test=(line+' '+word).strip()
   if line and width(d,test,font)>mw:
    lines.append(line);line=word
   else:line=test
  if line:lines.append(line)
 return lines or ['']
def fit(d,t,mw,mh,size=30,minsize=21,bold=False,leading=1.23):
 for z in range(size,minsize-1,-1):
  ft=f(z,bold);lines=wrap(d,t,ft,mw);step=math.ceil(z*leading)
  if len(lines)*step<=mh and all(width(d,s,ft)<=mw+0.1 for s in lines):return ft,lines,step
 raise ValueError(f'Text overflow: {t[:120]} / box {mw}x{mh}')
def txt(d,x,y,t,ft,color=INK):d.text((x,y),str(t),font=ft,fill=color,anchor='lt')
def block(d,box,t,sz=30,minimum=21,bold=False,color=INK,leading=1.23):
 x,y,w,h=box;ft,ls,step=fit(d,t,w,h,sz,minimum,bold,leading)
 for i,s in enumerate(ls):txt(d,x,y+i*step,s,ft,color)
 return len(ls)*step
def base():
 im=Image.new('RGB',(W,H))
 d=ImageDraw.Draw(im)
 for y in range(H):
  k=y/H;d.line((0,y,W,y),fill=(int(19+15*k),int(9+4*k),int(11+5*k)))
 d.rectangle((0,0,18,H),fill='#c43338')
 return im,d
def roundbox(d,box,fill=PANEL,outline=LINE,sw=2):
 d.rounded_rectangle(box,18,fill=fill,outline=outline,width=sw)
def dashed(d,x1,y1,x2,y2,color=GOLD):
 for x in range(int(x1),int(x2),24):d.line((x,y1,min(x+13,x2),y2),fill=color,width=3)
def header(d,it,lang):
 q=it[lang];num=it['id'].split('-')[0]
 txt(d,64,38,'PRISONRECORDS  /  '+('REGISTRO FINANCIERO' if lang=='es' else 'FINANCIAL RECORD')+'  /  '+num,f(23,True),ACCENT)
 d.line((64,76,W-64,76),fill=LINE,width=2)
 th=block(d,(64,93,1472,136),q['title'],56,44,True,INK,1.10)
 lh=block(d,(64,100+th,1472,83),q['lead'],28,24,False,MUTED,1.25)
 top=max(255,122+th+lh)
 if top>315:raise ValueError(('header',it['id'],lang,top))
 return top
def footer(d,q,lang):
 d.rectangle((18,979,W,H),fill='#5b151b')
 label=('FUENTES: ' if lang=='es' else 'SOURCES: ')+q['source']
 block(d,(64,994,1114,42),label,20,16,True,'#fff0e7',1.17)
 ft=f(19,True);t='prisonrecords.github.io'
 txt(d,W-64-width(d,t,ft),1006,t,ft,INK)
def notes(d,it,lang,top=734):
 q=it[lang]
 for i,n in enumerate(q['notes']):
  x=64+i*747;right=x+725
  roundbox(d,(x,top,right,954),'#261b1b','#6d4943')
  d.rectangle((x+1,top+16,x+5,938),fill=GOLD if i else ACCENT)
  lab=block(d,(x+23,top+19,678,60),n['label'],23,18,True,GOLD if i else ACCENT,1.14)
  block(d,(x+23,top+30+lab,678,954-(top+30+lab)-15),n['body'],27,21,False,INK,1.23)
def regular(d,it,lang,top):
 q=it[lang];typ=it['type'];ps=q['panels'];n=len(ps)
 end=707;gap=42 if typ=='flow' else 23
 cw=(1472-gap*(n-1))/n
 for i,p in enumerate(ps):
  x=round(64+i*(cw+gap));right=round(x+cw)
  isopen=(typ=='gap' and i>=2)
  roundbox(d,(x,top,right,end),'#292020' if isopen else PANEL,GOLD if isopen else LINE)
  if isopen:
   dashed(d,x+21,top+7,right-21,top+7)
  else:
   d.rectangle((x+18,top+5,right-18,top+11),fill='#b73539')
  inner=right-x-40
  la=block(d,(x+20,top+27,inner,71),p['label'],24,19,True,GOLD if isopen else ACCENT,1.15)
  hy=top+38+la
  hh=block(d,(x+20,hy,inner,145),p['headline'],49 if n<4 else 43,30,True,INK,1.10)
  by=hy+hh+22
  d.line((x+20,by-9,right-20,by-9),fill=LINE,width=2)
  block(d,(x+20,by,inner,end-by-23),p['body'],31 if n==2 else 28,22,False,INK,1.24)
  if typ=='flow' and i<n-1:
   mid=top+(end-top)//2;xx=right+7
   d.line((xx,mid,xx+23,mid),fill=ACCENT,width=5)
   d.polygon([(xx+23,mid),(xx+12,mid-8),(xx+12,mid+8)],fill=ACCENT)
 notes(d,it,lang)
def chart(d,it,lang,top):
 q=it[lang];left=151;right=1510;yt=top+55;yb=660
 if yt>=yb-245:raise ValueError('chart area too short')
 ys=yb-yt
 if 'values' in it:
  data=it['values'];maxv=11.0; ticks=[0,2.5,5,7.5,10]
  for v in ticks:
   y=yb-round(v/maxv*ys)
   d.line((left,y,right,y),fill='#523536',width=2)
   label=f'{v:g}%';txt(d,left-19-width(d,label,f(23)),y-12,label,f(23),MUTED)
  for i,row in enumerate(data):
   cx=left+(i+.5)*(right-left)/len(data)
   for j,(key,col) in enumerate([('ice',ACCENT),('all','#aab3ba')]):
    v=row[key];x=int(cx+(-96 if j==0 else 18));bw=78;hh=max(2,round(v/maxv*ys));y=yb-hh
    d.rectangle((x,y,x+bw,yb),fill=col)
    t=f'{v:.3f}%';ft=f(24,True);txt(d,x+bw/2-width(d,t,ft)/2,y-32,t,ft,col)
   year=row['year'];ft=f(25,True);txt(d,cx-width(d,year,ft)/2,yb+9,year,ft,INK)
   dol=['$0.98M','$106.42M','$670.56M'][i]
   txt(d,cx-width(d,dol,f(22))/2,yb+41,dol,f(22),MUTED)
  d.rectangle((left,top+3,left+26,top+24),fill=ACCENT)
  txt(d,left+37,top,'ICE',f(23,True),INK)
  d.rectangle((left+155,top+3,left+181,top+24),fill='#aab3ba')
  txt(d,left+192,top,('TOTAL FEDERAL' if lang=='es' else 'ALL FEDERAL'),f(23,True),INK)
 else:
  data=it['royalties'];maxv=460;ticks=[0,100,200,300,400]
  for v in ticks:
   y=yb-round(v/maxv*ys)
   d.line((left,y,right,y),fill='#523536',width=2)
   label=f'{v}';txt(d,left-20-width(d,label,f(22)),y-12,label,f(22),MUTED)
  for i,row in enumerate(data):
   cx=left+(i+.5)*(right-left)/len(data);v=row['v'];hh=round(v/maxv*ys);x=int(cx-50);y=yb-hh
   d.rectangle((x,y,x+100,yb),fill=ACCENT if row['year']!='2008' else '#bf7770')
   label=f'{v:.1f}';ft=f(24,True)
   txt(d,cx-width(d,label,ft)/2,y-32,label,ft,INK)
   yr=row['year'];txt(d,cx-width(d,yr,ft)/2,yb+13,yr,ft,INK)
  txt(d,left,top,('MILLONES DE USD' if lang=='es' else 'USD MILLIONS'),f(23,True),ACCENT)
 notes(d,it,lang)
manifest=[]
for it in STORY['items']:
 for lang in ['en','es']:
  im,d=base()
  top=header(d,it,lang)
  if it['type']=='chart':chart(d,it,lang,top)
  else:regular(d,it,lang,top)
  footer(d,it[lang],lang)
  path=OUT/(it['id']+'-'+lang+'.png')
  im.save(path,optimize=True)
  manifest.append({'id':it['id'],'lang':lang,'file':path.name,'size':list(im.size),'bytes':path.stat().st_size})
  print('rendered',path.name,path.stat().st_size)
# A separate social card, not an additional analytical graphic.
for lang in ['en','es']:
 im=Image.new('RGB',(1200,630),'#1a0e10');d=ImageDraw.Draw(im)
 d.rectangle((0,0,17,630),fill='#c43338')
 txt(d,58,50,'PRISONRECORDS',f(32,True),ACCENT)
 title='Follow the money.' if lang=='en' else 'Sigue el dinero.'
 block(d,(58,116,1080,112),title,78,62,True,INK,1.1)
 subtitle='Public authority. Private financial interests.' if lang=='en' else 'Autoridad pública. Intereses financieros privados.'
 block(d,(60,242,1080,91),subtitle,38,31,False,MUTED,1.2)
 for i,(num,label) in enumerate([('106','CASE HISTORIES' if lang=='en' else 'CASOS'),('21','VISUAL COMPARISONS' if lang=='en' else 'COMPARACIONES')]):
  x=58+i*556;roundbox(d,(x,350,x+527,517),PANEL,LINE)
  txt(d,x+23,369,num,f(64,True),INK)
  txt(d,x+23,464,label,f(24,True),ACCENT)
 txt(d,60,563,'prisonrecords.github.io  /  10 DEC 2026',f(24,True),MUTED)
 im.save(OUT/('share-'+lang+'.jpg'),quality=94,subsampling=0)
(OUT/'graphic-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
assert len(manifest)==2*len(STORY['items'])
print('TOTAL',len(manifest),'graphics')
