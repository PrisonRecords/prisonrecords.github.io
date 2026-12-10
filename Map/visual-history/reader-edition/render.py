from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,math,os,sys
W=Path(__file__).resolve().parent
S=W/'files'
DATA=json.loads((W/'story.json').read_text(encoding='utf8'))
OUT=S/'Map/visual-history/reader-edition'
OUT.mkdir(parents=True,exist_ok=True)
WIDTH,HEIGHT=1600,900
WHITE='#fff6ed'; MUTED='#e8c4bf'; RED='#ff5b60'; GOLD='#f1ce93'; EDGE='#79383e'; PANEL='#32191d'
FONTS=Path(r'C:\Windows\Fonts')
def font(z,b=False):return ImageFont.truetype(str(FONTS/('segoeuib.ttf' if b else 'segoeui.ttf')),z)
def width(d,t,f):return d.textlength(t,font=f)
def wrap(d,t,f,m):
 lines=[]
 for a in str(t).split('\n'):
  line=''
  for word in a.split():
   p=(line+' '+word).strip()
   if line and width(d,p,f)>m:lines.append(line);line=word
   else:line=p
  if line:lines.append(line)
 return lines or ['']
def block(d,x,y,w,h,t,size=32,minsize=20,b=False,color=WHITE,leading=1.2):
 for z in range(size,minsize-1,-1):
  f=font(z,b);ls=wrap(d,t,f,w);step=math.ceil(z*leading)
  if len(ls)*step<=h and max(width(d,l,f) for l in ls)<=w:
   for i,l in enumerate(ls):d.text((x,y+i*step),l,font=f,fill=color,anchor='lt')
   return len(ls)*step
 raise ValueError(f'overflow {t} {w}x{h}')
def box(d,x,y,w,h,fill=PANEL,outline=EDGE):
 d.rounded_rectangle((x,y,x+w,y+h),radius=16,fill=fill,outline=outline,width=2)
def arrow(d,x,y,x2,kind='arrow'):
 if kind=='plus':
  d.line((x+4,y,x2-4,y),fill=GOLD,width=4)
  d.line(((x+x2)//2,y-12,(x+x2)//2,y+12),fill=GOLD,width=4)
 elif kind=='equals':
  for a in [-7,7]:d.line((x+3,y+a,x2-3,y+a),fill=GOLD,width=4)
 elif kind=='arrow':
  d.line((x+2,y,x2-4,y),fill=RED,width=4)
  d.polygon([(x2-4,y),(x2-17,y-9),(x2-17,y+9)],fill=RED)
def render(g,lang):
 q=g[lang];im=Image.new('RGB',(WIDTH,HEIGHT),'#1b0e11');d=ImageDraw.Draw(im)
 for y in range(HEIGHT):d.line((0,y,WIDTH,y),fill=(20+int(y*7/HEIGHT),9+int(y*4/HEIGHT),13+int(y*4/HEIGHT)))
 d.rectangle((0,0,15,HEIGHT),fill='#ca333e')
 block(d,48,25,1500,32,('PRISONRECORDS / FINANCIAL RECORDS' if lang=='en' else 'PRISONRECORDS / REGISTROS FINANCIEROS')+' / '+g['id'].split('-')[0],22,18,True,RED)
 d.line((48,65,1552,65),fill=EDGE,width=2)
 h=block(d,48,81,1504,100,q['title'],51,36,True,leading=1.08)
 block(d,50,91+h,1500,63,q['sub'],26,21,False,MUTED,1.13)
 top=224
 for i,lane in enumerate(q['lanes']):
  y=top+i*234
  label=lane['name']
  if g['id']=='01-origin' and i==1:label='LEGAL AND POLICY TIMELINE' if lang=='en' else 'CRONOLOGIA LEGAL Y DE POLITICAS'
  block(d,50,y,1500,29,label,22,19,True,RED)
  steps=lane['steps'];n=len(steps);gap=49;cw=(1500-gap*(n-1))/n;by=y+40;bh=179
  for j,t in enumerate(steps):
   x=round(50+j*(cw+gap));r=round(x+cw)
   outline=GOLD if g['id']=='04-oversight' and i==1 else EDGE
   box(d,x,by,r-x,bh,outline=outline)
   color=GOLD if g['id']=='04-oversight' and i==1 else WHITE
   head=block(d,x+20,by+15,r-x-40,68,t['big'],40,27,True,color,1.1)
   block(d,x+20,by+head+27,r-x-40,bh-head-40,t['small'],27,21,False,WHITE,1.18)
   if j<n-1:
    end=x+round(cw)+gap
    if g['id']=='03-company-books':
     k='none' if i==0 else ('plus' if j==0 else 'equals')
    elif g['id']=='04-oversight' and i==1:k='none'
    else:k='arrow'
    arrow(d,r+7,by+89,end-7,k)
 box(d,50,703,1500,135,fill='#281b1a',outline='#846052')
 block(d,70,719,1460,105,q['note'],25,20,False,WHITE,1.18)
 d.rectangle((15,853,WIDTH,HEIGHT),fill='#661b23')
 block(d,48,865,1498,30,('SOURCES: ' if lang=='en' else 'FUENTES: ')+q['source'],18,14,True,WHITE,1.12)
 p=OUT/(g['id']+'-'+lang+'.png');im.save(p,optimize=True)
 return {'id':g['id'],'lang':lang,'file':p.name,'width':WIDTH,'height':HEIGHT,'bytes':p.stat().st_size}
manifest=[]
for g in DATA['graphics']:
 for lang in ('en','es'):
  m=render(g,lang);manifest.append(m);print(m['file'],m['bytes'])
(OUT/'graphic-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
assert len(manifest)==12
