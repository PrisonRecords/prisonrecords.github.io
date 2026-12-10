#!/usr/bin/env python3
"""Render the maintained reading guide, graphics and current data navigation."""
from pathlib import Path
import argparse,csv,datetime,hashlib,html,io,json,re,shutil
from decimal import Decimal
from urllib.parse import quote
import markdown

SITE="https://prisonrecords.github.io/"
REPO="https://github.com/PrisonRecords/prisonrecords.github.io/blob/main/"
CASE_ROOT="Pipeline/ICE and federal funding/Emergency procurement and detention spending/"
FED=CASE_ROOT+"01 - Federal CoreCivic awards and subsequent distributions/index.html"
LA=CASE_ROOT+"02 - Louisiana Camp J renovation and ICE47 operations/index.html"
GEO=CASE_ROOT+"03 - GEO Group ICE funding and political contributions/index.html"
def url(p):
 # Markdown documents open in GitHub's readable renderer; pages use the site.
 return (REPO if p.split("#",1)[0].endswith(".md") else SITE)+quote(p,safe="/#?=&+%")
def esc(t):return html.escape(str(t),quote=True)
def write(p,t):
 p.parent.mkdir(parents=True,exist_ok=True);b=t.encode("utf8") if isinstance(t,str) else t
 if not p.exists() or p.read_bytes()!=b:p.write_bytes(b)
def markdown_html(t):
 out=markdown.markdown(t,extensions=["tables","fenced_code","sane_lists"])
 return re.sub(r"(<table>.*?</table>)",r'<div class="table-wrap">\1</div>',out,flags=re.S)
def public_links(t):
 return re.sub(r'href="(https://prisonrecords\.github\.io/[^"]*)"',lambda m:'href="'+m[1]+'"',t)
def header(lang="en"):
 es=lang=="es"
 home=url("Map/Site/es.html") if es else SITE
 return f'''<a class="skip" href="#main">{"Ir al contenido" if es else "Skip to content"}</a><header><div class="top">
<a class="brand" href="{home}">PRISON RECORDS</a><nav class="primary-nav" aria-label="{"Secciones" if es else "Sections"}">
<a href="{home}#federal">Federal</a><a href="{home}#louisiana">{"Luisiana" if es else "Louisiana"}</a><a href="{url("Map/comparative-studies/index.html")}">{"Estudios (inglés)" if es else "Studies"}</a><a href="{url("Map/map.html")}">{"Mapa" if es else "Map"}</a><a href="{url("Trilium/index.html")}">{"Cuaderno" if es else "Notebook"}</a></nav>
<nav class="language" aria-label="{"Idioma" if es else "Language"}"><a lang="en" hreflang="en" href="{SITE}" {"aria-current='page'" if not es else ""}>English</a><a lang="es" hreflang="es" href="{url("Map/Site/es.html")}" {"aria-current='page'" if es else ""}>Español</a></nav></div></header>'''
def document(title,body,lang="en",canonical=SITE,description="",image=""):
 es=lang=="es";home=url("Map/Site/es.html") if es else SITE
 description=description or ("Sigue las órdenes de emergencia, los contratos de detención, los pagos públicos y los intereses financieros en sus documentos." if es else "Follow emergency authority, detention contracts, public payments and private financial interests through the source records.")
 image=image or url("Map/Site/assets/home/prisonrecords-reading-guide-20261209-"+lang+".jpg")
 alternates=f'<link rel="alternate" hreflang="en" href="{SITE}"><link rel="alternate" hreflang="es" href="{url("Map/Site/es.html")}">' if canonical in [SITE,url("Map/Site/es.html")] else ""
 return f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · PrisonRecords</title><meta name="description" content="{esc(description)}"><link rel="canonical" href="{canonical}">
<meta property="og:type" content="website"><meta property="og:site_name" content="PrisonRecords"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}"><meta property="og:url" content="{canonical}"><meta property="og:image" content="{image}"><meta property="og:image:secure_url" content="{image}"><meta property="og:image:type" content="image/jpeg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{esc(description)}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(title)}"><meta name="twitter:description" content="{esc(description)}"><meta name="twitter:image" content="{image}">
{alternates}
<link rel="stylesheet" href="{url("Map/Site/assets/home/reader.css")}"><link rel="icon" href="{url("Map/mark.png")}"><script defer src="{url("Map/Site/assets/home/home-links.js")}"></script>
</head><body data-series-guide="{url("Videos/watch.html")}" data-records-search="{url("Map/records-search.html")}">{header(lang)}<main id="main" class="shell">{body}</main>
<footer><div class="shell"><nav><a href="{home}">{"Inicio" if es else "Start here"}</a><a href="{url("Map/database/index.html")}">SQLite</a><a href="{url("Trilium/index.html")}">{"Cuaderno" if es else "Notebook"}</a><a href="https://github.com/PrisonRecords/prisonrecords.github.io">GitHub</a><a href="{url("Map/Publication records/Reader maintenance.md")}">{"Actualizaciones" if es else "Publication notes"}</a></nav><p>PrisonRecords · {"Edición de lectura · 9 de diciembre de 2026" if es else "Reading edition · December 9, 2026"}</p></div></footer></body></html>'''

def svg_text(x,y,lines,size=24,color="#f4f1e9",weight=400,line=31):
 if isinstance(lines,str):lines=[lines]
 return "".join(f'<text x="{x}" y="{y+i*line}" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}">{esc(s)}</text>' for i,s in enumerate(lines))
def graphic(which,lang):
 es=lang=="es";federal=which=="federal";link=url(FED if federal else LA)
 title=("Federal: emergencia → contratos → pagos" if es else "Federal: emergency → contracts → payments") if federal else ("Luisiana: emergencia → nueva LLC → pagos" if es else "Louisiana: emergency → new LLC → payments")
 if federal:
  steps=[
   ("1", "DECLARAR LA EMERGENCIA" if es else "DECLARE THE EMERGENCY", "20 ENE 2025" if es else "JAN 20, 2025", ["Trump declara la emergencia fronteriza." if es else "Trump declares a border emergency."]),
   ("2", "ELEGIR CONTRATISTAS" if es else "SELECT THE CONTRACTORS", "MAR–ABR 2025" if es else "MAR–APR 2025", ["Tres contratos de ICE; una oferta en cada uno." if es else "Three ICE contracts; one offer for each.", "CoreCivic: Midwest y California City. GEO: North Lake." if es else "CoreCivic: Midwest and California City. GEO: North Lake."]),
   ("3", "REGISTRAR LOS PAGOS" if es else "RECORD THE PAYMENTS", "$214.21M", ["$121.12M a CoreCivic · $93.09M a GEO." if es else "$121.12M to CoreCivic · $93.09M to GEO.", "Desembolsos de todas las órdenes de los tres contratos." if es else "Outlays across all orders under the three contracts."]),
   ("4", "SEGUIR LOS INTERESES" if es else "FOLLOW THE FINANCIAL INTERESTS", "2024–2026", ["$1M al comité inaugural; $5.628M de filiales de GEO a MAGA Inc." if es else "$1M to the inaugural committee; $5.628M from GEO firms to MAGA Inc.", "Declaración: Trump compró acciones de ambas el 30 ene 2025." if es else "Disclosure: Trump bought shares in both on Jan 30, 2025."])
  ]
  footer="USAspending, 8 dic 2026 · FEC · declaración financiera · contratos" if es else "USAspending, Dec 8, 2026 · FEC · financial disclosure · contract records"
 else:
  steps=[
   ("1","SUSPENDER LA LICITACIÓN" if es else "SUSPEND BIDDING","25 AGO 2025" if es else "AUG 25, 2025",["La orden de Landry suspende requisitos de contratación" if es else "Landry's order suspends procurement and public-bid", "y licitación para responder a la emergencia de Camp J." if es else "requirements for the Camp J emergency response."]),
   ("2","CONTRATAR CON LA LLC" if es else "SIGN WITH THE LLC","29 AGO 2025" if es else "AUG 29, 2025",["ICE 47 Processing Center LLC, creada 24 días antes." if es else "ICE 47 Processing Center LLC, formed 24 days earlier.", "Tope del contrato: $50,308,064." if es else "Operating agreement ceiling: $50,308,064."]),
   ("3","REGISTRAR LOS PAGOS" if es else "RECORD THE PAYMENTS","$15.43M",["Diez documentos estatales de pago a ICE 47." if es else "Ten state payment documents to ICE 47.", "5 dic 2025–28 oct 2026 · Total exacto: $15,428,097.47." if es else "Dec 5, 2025–Oct 28, 2026 · Exact total: $15,428,097.47."]),
   ("4","EXIGIR LAS CUENTAS" if es else "REQUIRE THE ACCOUNTS","7 DIC 2026" if es else "DEC 7, 2026",["La entrega de documentos no incluyó las facturas de esos pagos." if es else "The records return did not supply invoices behind those payments.", "Siguiente: facturas, aprobaciones y conciliación de la cuenta." if es else "Next: invoices, approvals and the project-account reconciliation."])
  ];footer="Orden 25-094, §4 · acuerdo firmado · pagos estatales · inventario de entrega" if es else "Order 25-094, §4 · signed agreement · state postings · return inventory"
 out=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="820" viewBox="0 0 1200 820" role="img">',f'<title>{esc(title)}</title>','<rect width="1200" height="820" fill="#122a2f"/>','<rect x="0" y="0" width="1200" height="9" fill="#d95346"/>',svg_text(42,60,"PRISON RECORDS  /  "+("EL RASTRO DEL DINERO" if es else "THE MONEY TRAIL"),18,"#eec767",700),svg_text(42,112,title,34,weight=700)]
 for i,(n,heading,when,lines) in enumerate(steps):
  y=148+i*146
  out.extend([f'<g><rect x="36" y="{y}" width="1128" height="130" rx="4" fill="{("#1c363c" if i%2==0 else "#183138")}"/>',f'<circle cx="75" cy="{y+39}" r="23" fill="#eec767"/>',svg_text(68,y+47,n,24,"#122a2f",700),svg_text(116,y+36,heading,19,"#eec767",700),svg_text(116,y+76,lines,23,line=31),f'<text x="1133" y="{y+36}" text-anchor="end" font-family="Arial,sans-serif" font-size="20" font-weight="700" fill="#ffffff">{esc(when)}</text></g>'])
 out.extend([svg_text(42,774,footer,17,"#d5dfda"),svg_text(42,804,"prisonrecords.github.io  ·  "+("Cronología completa y fuentes" if es else "Full chronology and source records"),17,"#eec767"),"</svg>"])
 return "".join(out)

def share_graphic(lang):
 es=lang=="es"
 out=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630" role="img">','<rect width="1200" height="630" fill="#122a2f"/>','<rect width="1200" height="10" fill="#d95346"/>',svg_text(48,63,"PRISON RECORDS  /  "+("DOCUMENTOS Y DINERO PÚBLICO" if es else "PUBLIC RECORDS. PUBLIC MONEY."),20,"#eec767",700),svg_text(48,139,["Poderes de emergencia." if es else "Emergency powers.","Contratos de detención." if es else "Detention contracts."],48,weight=800,line=58)]
 for x,label,amt,line1,line2 in [(48,"FEDERAL · ICE","$214.21M","Desembolsos a CoreCivic y GEO" if es else "Outlays to CoreCivic and GEO","Tres contratos · revisión del 8 dic 2026" if es else "Three contracts · checked Dec 8, 2026"),(622,"LUISIANA · CAMP 57" if es else "LOUISIANA · CAMP 57","$15.43M","Documentos estatales de pago a ICE 47" if es else "State payment documents to ICE 47","Diez registros · dic 2025–oct 2026" if es else "Ten postings · Dec 2025–Oct 2026")]:
  out.extend([f'<rect x="{x}" y="260" width="530" height="239" fill="#1e3d43" rx="6"/>',svg_text(x+25,303,label,20,"#eec767",700),svg_text(x+25,376,amt,59,weight=800),svg_text(x+25,423,line1,23),svg_text(x+25,466,line2,19,"#d5dfda")])
 out.extend([svg_text(48,552,"Quién autorizó. Quién cobró. Qué muestran las cuentas." if es else "Who authorized it. Who received it. What the accounts show.",27,weight=700),svg_text(48,599,"prisonrecords.github.io  ·  "+("Fuentes en cada paso" if es else "Sources at every step"),22,"#eec767"),"</svg>"])
 return "".join(out)

def films(lang):
 es=lang=="es";titles=["¿Es un soborno o es un negocio?","Las LLC","El gobernador"] if es else ["Is It a Bribe or Is It a Business?","The LLCs","The Governor"]
 out=['<div class="films">']
 for n,title in enumerate(titles,1):
  base=f"Videos/{lang}/{n:02}/"
  out.append(f'<article class="film"><small>{"Episodio" if es else "Episode"} {n}</small><h3><a href="{url(base+"index.html")}">{title}</a></h3><video controls playsinline preload="none" poster="{url(base+"cover.jpg")}" aria-label="{title}"><source src="{url(base+"video.mp4")}" type="video/mp4"><track kind="captions" src="{url(base+"captions.vtt")}" srclang="{lang}" label="{lang}" default></video><p class="film-links"><a href="{url(base+"index.html")}">{"Ver y compartir" if es else "Watch and share"}</a><a download href="{url(base+"video.mp4")}">{"Descargar MP4" if es else "Download MP4"}</a><a href="{url(base+"captions.vtt")}">{"Subtítulos" if es else "Captions"}</a></p></article>')
 return "".join(out)+"</div>"

def homepage(md,lang):
 es=lang=="es";parts=re.split(r"(?m)^## (.+)\n",md)
 intro=parts[2];intro=re.sub(r"(?m)^\[Read the public.*$|^\[Leer la investigaci.*$","",intro)
 body=f'<section class="hero"><p class="eyebrow">{"Dinero público / Contratos privados / Libertad humana" if es else "Public money / Private contracts / Human liberty"}</p><h1>{esc(parts[1])}</h1><div class="intro">{markdown_html(intro)}</div><div class="case-jumps"><a class="jump" href="#federal"><small>Federal · ICE</small><strong>$214.21M</strong><span>{"Desembolsos a CoreCivic y GEO" if es else "Recorded outlays to CoreCivic and GEO"}</span></a><a class="jump" href="#louisiana"><small>{"Luisiana" if es else "Louisiana"} · Camp 57</small><strong>$15.43M</strong><span>{"Documentos de pago a ICE 47" if es else "State payment documents to ICE 47"}</span></a></div><ol class="route"><li><a href="#federal">1. {"Emergencia" if es else "Emergency authority"}</a></li><li><a href="#louisiana">2. {"Contratista" if es else "Contractor selection"}</a></li><li><a href="#accounts">3. {"Cuentas" if es else "Company accounts"}</a></li><li><a href="#oversight">4. {"Control" if es else "Enforcement"}</a></li><li><a href="#evidence">5. {"Documentos" if es else "Source records"}</a></li></ol></section>'
 ids=["federal","louisiana","accounts","oversight","parish-files","studies","evidence","episodes"]
 for i in range(3,len(parts),2):
  title,text=parts[i],parts[i+1];j=(i-3)//2;ident=ids[j] if j<len(ids) else "section-"+str(j)
  body+=f'<section class="chapter" id="{ident}"><h2>{esc(title)}</h2>'
  if ident in ("federal","louisiana"):
   img=f"Map/reading-guide/{ident}-{lang}.svg";case=FED if ident=="federal" else LA
   lazy='loading="lazy"' if ident=="louisiana" else ''
   body+=f'<figure class="figure"><a href="{url(case)}"><img src="{url(img)}" width="1200" height="820" alt="{esc(title)}" {lazy}></a><figcaption><a href="{url(case)}">{"Abrir la cronología y sus documentos" if es else "Open the chronology and its documents"}</a> · <a href="{url(img)}">{"Abrir el gráfico ampliado" if es else "Open the full-size graphic"}</a></figcaption></figure>'
  if ident=="episodes":body+=films(lang)+f'<p><a href="{url("Videos/README.md")}">{"Transcripciones, fuentes y enlaces sociales" if es else "Transcripts, source records and social links"}</a> · <a href="{url("Game/index.html")}">Game of Loans</a></p>'
  else:body+=markdown_html(text)
  if ident=="studies":body+=f'<p><a class="button secondary" href="{url("Map/comparative-studies/index.html")}">{"Ver todos los estudios por tema (en inglés)" if es else "Browse all studies by question"}</a></p>'
  if ident=="evidence":body+=f'<p class="counts" id="current-counts"><a href="{url("Map/database/build-manifest.json")}">{"Edición y cobertura de los datos" if es else "Data edition and coverage"}</a></p>'
  body+="</section>"
 return body

def main():
 ap=argparse.ArgumentParser();ap.add_argument("--repo",type=Path,required=True);args=ap.parse_args();r=args.repo.resolve();guide=r/"Map/reading-guide"
 # Reconcile the displayed money to the maintained source rows before rendering.
 fed_csv=CASE_ROOT+"01 - Federal CoreCivic awards and subsequent distributions/records/trump-circle-contracts-and-contributions.csv"
 la_csv="Parishes/West Feliciana Parish/Louisiana ICE Processing Center - Camp57/Finances/Camp57 payment document register.csv"
 frows=list(csv.DictReader((r/fed_csv).open(encoding="utf-8-sig")));contracts=[x for x in frows if x["kind"]=="urgency contract"]
 if len(contracts)!=3 or sum(Decimal(x["paid_usd"]) for x in contracts)!=Decimal("214211085.19") or sum(Decimal(x["committed_usd"]) for x in contracts)!=Decimal("409651869.55"):raise ValueError("Federal source totals changed; refresh narrative and graphic together.")
 lrows=list(csv.DictReader((r/la_csv).open(encoding="utf-8-sig")))
 amount_key=next((k for k in ["payment_usd","amount_usd","amount","usd"] if k in lrows[0]),None)
 if amount_key is None:raise ValueError("Review Louisiana payment-column schema.")
 if len(lrows)!=10 or sum(Decimal(x[amount_key].replace(",","").replace("$","")) for x in lrows)!=Decimal("15428097.47"):raise ValueError("Louisiana postings changed; refresh narrative and graphic together.")
 write(guide/"case-source-checks.json",json.dumps({"federal_contracts":contracts,"louisiana_payment_rows":len(lrows),"louisiana_total":"15428097.47","inputs":[{"path":p,"sha256":hashlib.sha256((r/p).read_bytes()).hexdigest()} for p in [fed_csv,la_csv]]},ensure_ascii=False,indent=2)+"\n")
 source={lang:(guide/f"README.{lang}.md").read_text(encoding="utf-8-sig") for lang in ["en","es"]}
 for lang,md in source.items():
  for which in ["federal","louisiana"]:write(guide/f"{which}-{lang}.svg",graphic(which,lang))
  svg=share_graphic(lang);asset=r/f"Map/Site/assets/home/prisonrecords-reading-guide-20261209-{lang}"
  write(asset.with_suffix(".svg"),svg)
  import fitz
  from PIL import Image
  with fitz.open(stream=svg.encode(),filetype="svg") as doc:
   pix=doc[0].get_pixmap(alpha=False);im=Image.frombytes("RGB",(pix.width,pix.height),pix.samples);im.save(asset.with_suffix(".jpg"),quality=92)
  readme=md
  for which,needle in [("federal","## 1."),("louisiana","## 2.")]:
   alt=("Recorrido del dinero federal" if which=="federal" else "Recorrido del dinero en Luisiana") if lang=="es" else ("Federal money trail" if which=="federal" else "Louisiana money trail")
   readme=re.sub(r"(?m)^("+re.escape(needle)+r".+)\n",lambda m:m[1]+"\n\n[!["+alt+"]("+url(f"Map/reading-guide/{which}-{lang}.svg") +")]("+url(FED if which=="federal" else LA)+")\n",readme,count=1)
  readme+="\n["+("Estudios por tema (en inglés)" if lang=="es" else "Browse every study by question")+"]("+url("Map/comparative-studies/index.html")+") · ["+("Carpetas del repositorio" if lang=="es" else "Repository folders")+"]("+url("Map/Publication records/Repository structure.md")+")\n"
  write(r/("README.md" if lang=="en" else "Map/Site/README.es.md"),readme)
  title="Poderes de emergencia. Contratos de detención." if lang=="es" else "Emergency powers. Detention contracts."
  desc="Sigue dos casos: $214.21 millones en desembolsos federales a CoreCivic y GEO, y $15.43 millones en documentos de pago de Luisiana a ICE 47. Órdenes, contratos, cuentas e intereses financieros, con fuentes." if lang=="es" else "Follow two cases: $214.21 million in federal outlays to CoreCivic and GEO, and $15.43 million in Louisiana payment documents to ICE 47. Emergency orders, contracts, accounts and financial interests—with sources."
  page=document(title,homepage(md,lang),lang,SITE if lang=="en" else url("Map/Site/es.html"),desc)
  write(r/("index.html" if lang=="en" else "Map/Site/es.html"),page)
  if lang=="en":write(r/"Map/Site/index.html",page.replace('<link rel="canonical" href="'+SITE+'">','<link rel="canonical" href="'+SITE+'">'))
 # Old hash links have stable destinations on both language entrances.
 write(r/"Map/Site/assets/home/home-links.js","""(() => {
  const sections=new Set(['#federal','#louisiana','#accounts','#oversight','#parish-files','#studies','#maps','#evidence','#episodes']);
  function route(){
    const h=location.hash;
    if(/^#(?:part-\\d\\d|player-\\d\\d|governor-film|governor-records)$/.test(h)){location.replace(document.body.dataset.seriesGuide||'/Videos/watch.html');return;}
    if(/^#(?:record=|set=|q=)/.test(h)||['#records','#notes','#sources','#data'].includes(h)){location.replace((document.body.dataset.recordsSearch||'/Map/records-search.html')+h);return;}
    document.querySelectorAll('.language a').forEach(a=>a.hash=sections.has(h)?h:'');
    const aliases={'#evidence-summary':'#federal','#story-step-1':'#federal','#story-step-2':'#louisiana','#story-step-3':'#parish-files','#story-step-4':'#accounts','#story-step-5':'#oversight','#story-step-6':'#evidence','#maps':'#evidence'};
    if(aliases[h]){history.replaceState(null,'',aliases[h]);document.querySelector(aliases[h])?.scrollIntoView();}
  } route();addEventListener('hashchange',route);
})();
""")
 studies=[
  ('Political events and financial interests', '40 dated cases trace authority, recipients, financial instruments and oversight from Reagan onward.', 'Map/political-events/index.html'),
  ('Oil control and contractor payments', 'Iraq oil revenues and Iran payment restrictions, with distinct contractor and personal-benefit measures.', 'Map/financial-history/oil-comparison/index.html'),
  ('DOJ succession and Antitrust staffing', 'The December 9 order, earlier vacancies, staffing directives and appointment guardrails.', 'Map/doj-succession/index.html'),
  ("Presidents and election candidates","Dated company roles, financial disclosures, public decisions and claim-by-claim receipts.","Map/presidential-elections/index.html"),
  ("War, WTC, COVID and Iran finances","Dated contracts, insurance, corporate revenue and personal interests, with source receipts and accounting limits.","Map/financial-history/index.html"),
  ("COVID financial benefits","Company revenue, executive equity, Fauci's disclosed awards and institutional royalties.","Map/covid-finances/index.html"),
  ("Federal business deals","Intel, Nvidia, AMD, financing terms and the officials involved.","Law/Federal executive/Public disclosures/Government deals and financial interests/index.html"),
  ("Emergency-authority history","Declarations by administration, renewal and the powers invoked.","Law/Federal oversight/Emergency authority statistics - 20261209/index.html"),
  ("Montana financing","Landry's disclosed interest, Slate Storage, loan records and the ownership chain.","Law/Louisiana/Disclosed interests/Montana financing/index.html"),
  ("Private accounts and disclosure","Stocks, LLCs, public reporting fields, related parties and the records needed to follow distributions.","LLCs/Financial reporting and disclosure/Stocks and LLCs - limits of financial disclosure/index.html"),
  ("Audit findings and enforcement","What an audit found, how officials responded, and the documented consequence.","LLCs/Financial reporting and disclosure/Audit findings versus actual enforcement/Correction versus accountability - 20261209/index.html")
 ]
 body='<section class="subpage"><p class="eyebrow">Comparative studies</p><h1>One question at a time.</h1><p class="intro">Each study follows its own decisions, recipients and financial records. Start with the detention cases, then use these comparisons to examine the same accounting and oversight questions elsewhere.</p><p><a class="button" href="'+SITE+'">Start with the two detention cases</a></p><div class="study-grid">'
 for title,summary,path in studies:body+=f'<article class="card"><h3><a href="{url(path)}">{title}</a></h3><p>{summary}</p></article>'
 body+='</div><h2>Images with their evidence</h2><p>Open a case to read the record behind the image.</p><div class="evidence-gallery">'
 for fname,title,caption,path in [
  ("appleton-report.png","The prison purchase","The purchase price, previous offers and operating agreements.",FED.replace("/index.html","/Property sales and shareholder returns/index.html")),
  ("commerce-report.png","Commerce and financial interests","Business roles, resignations, financing terms and the source records.","Law/Federal executive/Public disclosures/Government deals and financial interests/index.html"),
  ("auditor-profile.png","The auditor and enforcement","The auditor's role and the documented history of findings and consequences.",studies[-1][2])]:
  if (guide/"assets"/fname).exists():body+=f'<article class="gallery-card"><a href="{url(path)}"><img loading="lazy" src="{url("Map/reading-guide/assets/"+fname)}" alt="{title}"></a><h3><a href="{url(path)}">{title}</a></h3><p>{caption}</p></article>'
 body+='</div><p><a href="'+url("Map/map.html")+'">Explore the full map</a> · <a href="'+url("Trilium/index.html")+'">Browse every notebook branch</a></p></section>'
 write(r/"Map/comparative-studies/index.html",document("Comparative studies",body,canonical=url("Map/comparative-studies/index.html")))
 write(r/"Map/comparative-studies/README.md","# Comparative studies\n\n[Start with the detention investigation]("+SITE+")\n\n"+"\n\n".join("## "+t+"\n\n"+d+"\n\n[Open the study]("+url(p)+")." for t,d,p in studies)+"\n")
 counts=json.loads((r/"Map/database/build-manifest.json").read_text(encoding="utf8"))
 c=counts["counts"];md=(r/"Map/database/README.md").read_text(encoding="utf8")
 table="\n\n## This edition\n\n| Included records | Count |\n|---|---:|\n"+"\n".join(f"| {title} | {c[key]:,} |" for title,key in [("Map items","nodes"),("Typed relationships","relationships"),("Financial entries","financial_entries"),("Source-located claims","claims"),("Evidence questions","evidence_questions"),("Citation occurrences","citations"),("Source-capture records","source_captures")])+"\n\n[Input hashes and build checks](build-manifest.json) · [Example SQL queries](queries.sql)\n"
 md=re.sub(r"\n## This edition\n.*","",md,flags=re.S)+table;write(r/"Map/database/README.md",md)
 db_body='<section class="subpage">'+markdown_html(md)+'</section>'
 # Relative links in the database text are resolved at the database URL.
 write(r/"Map/database/index.html",document("Download and query the evidence",db_body,canonical=url("Map/database/index.html")))
 # One current count record supplies the reader and future publication checks.
 public_counts={"source_commit":counts["git_commit"],"source_tree":counts["git_tree"],**c,"graph_source_citations":c["map_nodes_citations"]+c["map_relationships_citations"]}
 write(r/"Map/publication-counts.json",json.dumps(public_counts,indent=2)+"\n")
 print(json.dumps({"rendered_languages":list(source),"counts":public_counts,"graphics":6,"pages":["index.html","Map/Site/index.html","Map/Site/es.html","Map/comparative-studies/index.html","Map/database/index.html"]}))
if __name__=="__main__":main()
