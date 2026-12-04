"""Original editable comic assets for the first two lessons.

All characters are fictional adults. Money movement appears only in the
explicit fictional corrupt bargain or the labeled paycheck illustration.
No portraits, generated documentary imagery or third-party artwork.
"""
from PIL import Image,ImageDraw,ImageFont
import math

INK='#18212a'; PAPER='#fff7e7'; TEAL='#6fd7ce'; GOLD='#ffcb44'

def actor(role,uniform=False,pose='stand',size=280,font_path=None):
 im=Image.new('RGBA',(320,420));d=ImageDraw.Draw(im)
 color=TEAL if role=='worker' else '#a993e3' if role=='owner' else '#8ab1dc'
 if uniform: color='#df9b69' if role=='owner' else '#63b8ca'
 # A neutral, adult fictional character; differentiated by clothes, not identity.
 d.rounded_rectangle((91,170,230,332),24,fill=color,outline=INK,width=7)
 d.line((115,333,108,397),fill=INK,width=23);d.line((206,333,215,397),fill=INK,width=23)
 d.rounded_rectangle((80,389,120,411),9,fill=INK);d.rounded_rectangle((201,389,244,411),9,fill=INK)
 d.ellipse((108,58,219,177),fill='#d8a47f',outline=INK,width=7)
 d.pieslice((107,48,219,133),180,350,fill=INK)
 for x in [141,188]: d.ellipse((x-3,106,x+4,114),fill=INK)
 d.arc((145,126,185,151),0,170,fill=INK,width=4)
 if uniform:
  d.rectangle((112,191,207,244),fill=PAPER,outline=INK,width=4)
  f=ImageFont.truetype(font_path(),25)
  d.text((122,202),'CO. B' if role=='owner' else 'CO. A',font=f,fill=INK)
  d.line((121,171,121,324),fill=INK,width=4);d.line((201,171,201,324),fill=INK,width=4)
 elif role=='official':
  d.polygon([(136,175),(185,175),(161,215)],fill=PAPER,outline=INK,width=3)
  d.polygon([(157,192),(171,193),(178,247),(162,263),(150,247)],fill='#ff8f7f',outline=INK,width=3)
 elif role=='worker':
  d.pieslice((102,40,225,130),180,360,fill=GOLD,outline=INK,width=6)
  d.rounded_rectangle((93,93,232,113),7,fill=GOLD,outline=INK,width=5)
 if role=='official':
  d.rounded_rectangle((188,261,223,307),5,fill=GOLD,outline=INK,width=3)
  d.line((199,272,213,272),fill=INK,width=3);d.line((199,282,213,282),fill=INK,width=3)
 # Arms keep a readable silhouette and show actual actions.
 if pose=='phone':
  d.line([(100,194),(64,163),(104,125)],fill=INK,width=18)
  d.rounded_rectangle((87,109,112,159),5,fill='#4c5360',outline=INK,width=4)
 else: d.line([(100,192),(73,280)],fill=INK,width=18)
 if pose=='point': d.line([(226,194),(268,206),(296,183)],fill=INK,width=18)
 else: d.line([(223,194),(245,281)],fill=INK,width=18)
 return im.resize((size,round(size*420/320)),Image.Resampling.LANCZOS)

def label(text,w,h,text_fit,size=42,minimum=30,color=INK,fill=None):
 im=Image.new('RGBA',(w,h),fill or (0,0,0,0))
 text_fit(im,text,(8,5,w-16,h-10),size=size,minimum=minimum,fill=color,align='center',max_lines=3)
 return im

def comic_stage(bg,layers,row,film,index,add_layer,a,cartoon,text_fit,pill,font_path):
 d=ImageDraw.Draw(bg);lang=film['language'];en=lang=='en';style=row['visual']['scene_style']
 pre=f's{index:02}-comic';dur=row['dur'];w=811
 # Bigger scene stage than the standard documentary cards.
 pill(d,(63,693,874,1284),'#e9e3d7',30,INK,5)
 d.rectangle((68,1208,869,1277),fill='#cfc5b3')
 def put(im,tag,x,y,delay=.1,end=None,**kw):
  if end is not None:kw['end']=end
  add_layer(layers,im,f'{pre}-{tag}',x,y,delay=delay,mode=kw.pop('mode','up'),**kw)
 def lab(text,tag,x,y,ww=700,hh=74,delay=.1,end=None,size=42,minimum=30,fill=None):
  im=label(text,ww,hh,text_fit,size,minimum,fill=fill)
  put(im,tag,x,y,delay,end,mode='pop')
 def human(role,tag,x,y,uniform=False,pose='stand',delay=.1,end=None,size=270,**kw):
  put(actor(role,uniform,pose,size,font_path),tag,x,y,delay,end,float=.8,**kw)
 def icon(kind,tag,x,y,size=210,delay=.1,end=None):
  put(cartoon(kind,size,TEAL),tag,x,y,delay,end,mode='pop',float=1.0)
 if style=='worker_day':
  b1=max(2.2,dur*.30);b2=max(b1+2,dur*.62)
  lab('FICTIONAL ADULT' if en else 'ADULTO FICTICIO','fiction',110,711,700,55,size=31,minimum=30)
  human('worker','wake',130,795,pose='stand',end=b1)
  icon('bed','bed',494,875,225,end=b1)
  lab('WAKE UP' if en else 'DESPERTAR','wake-label',90,1168,740,70,end=b1)
  human('worker','call',130,795,pose='phone',delay=b1,end=b2)
  icon('family','family',494,865,225,delay=b1,end=b2)
  lab('CALL FAMILY' if en else 'LLAMAR A CASA','call-label',90,1168,740,70,delay=b1,end=b2)
  human('worker','work',130,795,pose='point',delay=b2)
  icon('clock','clock',494,852,225,delay=b2)
  lab('CLOCK IN' if en else 'EMPEZAR A TRABAJAR','work-label',90,1168,740,70,delay=b2,size=40)
 elif style in {'pay_cap','pay_split','pay_total','shop_total'}:
  if style=='pay_cap':
   human('worker','worker',108,822,size=260)
   lab('64%','number',420,815,392,156,size=112,minimum=105)
   lab('GENERAL CAP\nOF GROSS PAY' if en else 'LÍMITE GENERAL\nDEL SUELDO BRUTO','cap-label',408,996,415,115,size=38,minimum=34)
   lab('Historical 2015 policy · exceptions existed' if en else 'Regla de 2015 · hubo excepciones','limit',82,1193,766,67,size=31,minimum=29)
  elif style=='pay_split':
   lab('$100','gross',100,729,738,110,size=83,minimum=80)
   lab('GROSS PAY EXAMPLE' if en else 'EJEMPLO DE SUELDO BRUTO','gross-label',100,839,738,60,size=30,minimum=29)
   # Exact 64/36 bar. The animated fill is supplied by the renderer, not an estimated graphic.
   d.rounded_rectangle((107,929,827,996),12,fill=PAPER,outline=INK,width=4)
   lab('ROOM + BOARD' if en else 'COMIDA + ALOJAMIENTO','deduction-label',85,1131,448,95,size=33,minimum=30)
   lab('BEFORE OTHER\nDEDUCTIONS' if en else 'ANTES DE OTROS\nDESCUENTOS','remainder-label',532,1131,312,95,size=31,minimum=29)
  elif style=='pay_total':
   icon('doc','audit',114,852,253)
   lab('$35.5M' if en else '$35,5M','total',389,827,435,140,size=81,minimum=70)
   lab('ROOM + BOARD\nDEDUCTIONS' if en else 'DESCUENTOS DE\nCOMIDA Y ALOJAMIENTO','total-label',372,1004,465,134,size=37,minimum=33)
   lab('2015 PROGRAM TOTAL' if en else 'TOTAL DEL PROGRAMA EN 2015','period',94,1196,742,60,size=32,minimum=30)
  else:
   icon('store','shop',108,856,260)
   lab('$4.1M' if en else '$4,1M','sales',389,827,435,140,size=86,minimum=75)
   lab('COMMISSARY SALES' if en else 'VENTAS DE\nTIENDAS INTERNAS','sales-label',372,1004,465,134,size=39,minimum=35)
   lab('SALES ≠ PROFIT' if en else 'VENTAS ≠ GANANCIAS','limit',94,1196,742,60,size=36,minimum=32)
 elif style=='bribe':
  human('owner','owner',100,842,pose='point',size=255)
  human('official','official',523,842,size=255)
  lab('BUSINESS OWNER' if en else 'EMPRESARIO','owner-label',80,752,330,78,size=31,minimum=29)
  lab('PUBLIC OFFICIAL' if en else 'FUNCIONARIO','official-label',506,752,330,78,size=31,minimum=29)
  icon('money','money',374,887,116,delay=.75,end=max(2.6,dur*.55))
  lab('OFFICIAL FAVOR' if en else 'FAVOR OFICIAL','favor',327,1022,280,96,delay=1.1,size=30,minimum=28)
  stamp=label('BRIBERY' if en else 'SOBORNO',640,110,text_fit,70,64,color=PAPER,fill='#b63835')
  put(stamp,'stamp',147,1127,delay=max(2.6,dur*.55),mode='stamp')
 elif style=='uniform_swap':
  change=min(2.,dur*.3)
  for role,x in [('owner',100),('official',523)]:
   human(role,role+'-plain',x,817,size=255,end=change)
   human(role,role+'-uniform',x,817,size=255,uniform=True,delay=change,mode='pop')
  lab('BUSINESS PAYMENT' if en else 'PAGO COMERCIAL','paper-label',100,752,735,92,size=42,minimum=35,fill=PAPER)
  lab('WHAT DID IT BUY?' if en else '¿QUÉ COMPRÓ?','question',140,1172,650,70,delay=change+.5,size=45,minimum=38)
 elif style=='service_check':
  icon('check','check',149,847,260)
  icon('question','question',523,847,260)
  lab('REAL WORK?' if en else '¿TRABAJO REAL?','work',90,1140,380,100,size=40,minimum=35)
  lab('OFFICIAL FAVOR?' if en else '¿FAVOR OFICIAL?','favor',475,1140,370,100,size=39,minimum=34)
  lab('OWNERS · SERVICES · RECORDS' if en else 'DUEÑOS · SERVICIOS · DOCUMENTOS','records',98,736,743,91,size=36,minimum=32)
 elif style=='badge_reveal':
  human('official','official',126,790,size=285,uniform=True,pose='point')
  icon('doc','records',535,847,245,delay=.45)
  lab('PUBLIC ROLE\nSTILL MATTERS' if en else 'EL CARGO PÚBLICO\nSIGUE IMPORTANDO','role',87,1176,430,85,size=31,minimum=29)
  lab('READ THE\nRECORDS' if en else 'LEE LOS\nDOCUMENTOS','record-label',506,1126,320,117,size=40,minimum=34)
 else:raise ValueError(style)
 return {'style':style,'exact_bar':style=='pay_split','fictional':style in {'worker_day','bribe','uniform_swap','service_check','badge_reveal'}}
