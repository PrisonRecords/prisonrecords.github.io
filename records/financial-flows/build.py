"""Build the English and Spanish public financial-record guides from figures.json."""
from pathlib import Path
from html import escape
import csv, json
R=Path(__file__).resolve().parent
d=json.loads((R/'figures.json').read_text('utf8'))
S=d['sources']
S['audit24finding']=S['audit24'].split('#')[0]+'#page=63'
S['note6']=S['audit24'].split('#')[0]+'#page=30'
S['winnrecon']=S['winn'].split('#')[0]+'#page=45'
S['ownership_members']=S['ownership'].split('#')[0]+'#page=3'
S['claims']='claims.csv'
S['transactions']='state-postings.csv'
S['paymentdocs']='payment-documents.csv'
S['primary']='exhibits.json'
S['raw']='evidence.zip'
S['library']='../../evidence-library/README.md'
S['local']='../union-parish/'
S['monthly']='../union-parish/monthly-receipts.json'
S['fullarchive']='../union-parish/evidence.zip'
titles={
'audit24':('FY2024 sheriff audit · Statement E','Auditoría 2024 · Estado E'),
'fiduciary24':('Statement H · PDF p. 20','Estado H · PDF pág. 20'),
'balance24':('Statement G · PDF p. 19','Estado G · PDF pág. 19'),
'audit24finding':('Finding 2024-2 · PDF p. 63','Hallazgo 2024-2 · PDF pág. 63'),
'note6':('Note 6 · PDF p. 30','Nota 6 · PDF pág. 30'),
'audit25':('FY2025 audit · Statement E','Auditoría 2025 · Estado E'), 'resolved':('FY2025 follow-up · PDF p. 67','Seguimiento de 2025 · PDF pág. 67'),
'winnrecon':('FY2025 reconciliation · PDF p. 45','Conciliación de 2025 · PDF pág. 45'),
'winn':('FY2025 sponsorship note · PDF p. 42','Convenio de patrocinio · PDF pág. 42'),
'ownership':('2014 filing · p. 2','Solicitud de 2014 · pág. 2'),
'ownership_members':('Declared interests · p. 3','Participaciones declaradas · pág. 3'),
'ownership_docket':('Regulator’s docket TC14-025','Expediente regulatorio TC14-025'),
'ice_audit':('FY2020 finding 2020-3 · PDF p. 60','Hallazgo 2020-3 · PDF pág. 60'),
'ice_contract':('Federal detention agreement and amendment','Convenio federal de detención y enmienda'),
'union':('Commission minutes · Nov 5, 2024','Acta de la comisión · 5 nov. 2024'),
'monthly':('Monthly receipt register','Registro mensual de ingresos'),
'order':('Executive Order 14165 · §5','Orden ejecutiva 14165 · §5'),
'law':('Public Law 119-21 · §90003(a)','Ley Pública 119-21 · §90003(a)'),
'budget':('Legislative Fiscal Office · p. 77','Oficina Fiscal Legislativa · pág. 77'),
'camp':('Louisiana budget adjustment · p. 22','Ajuste presupuestario de Luisiana · pág. 22'),
'contract':('Axios contract reporting · Jan 8, 2026','Contrato consultado por Axios · 8 ene. 2026'),
'gao':('GAO-27-108665 · fixed beds, p. 23','GAO-27-108665 · camas contratadas, pág. 23'),
'public':('State payment record and filters','Registro de pagos estatales y filtros'),
'photo_page':('Sheriff’s facility photograph','Fotografía del centro publicada por el sheriff'),
'local':('Parish records and documents','Registros y documentos de las parroquias'),
'library':('Full repository evidence catalog','Catálogo de pruebas del repositorio'),
'primary':('Primary exhibit index and SHA-256','Índice de documentos y huellas SHA-256'),
'raw':('Download supporting records (ZIP)','Descargar documentación (ZIP)'),
'transactions':('State expenditure rows (CSV)','Gastos estatales por partida (CSV)'),
'paymentdocs':('State payment documents (CSV)','Documentos de pago del estado (CSV)'),
'claims':('Claim-by-claim source ledger (CSV)','Fuentes de cada afirmación (CSV)'),
'fullarchive':('Parish archive (ZIP)','Archivo de las parroquias (ZIP)')}
# Each entry keeps the effective period and evidence class next to the figure.
rows=[
('CAT-01','2024','operating revenue',8051920,'Governmental correctional receipts','Ingresos públicos por servicios penitenciarios','audit24'),
('CAT-02','2024','operating revenue',845057,'Combined telephone and commissary revenue','Ingresos conjuntos de telefonía y economato','audit24'),
('CAT-03','2024','opening balance',1109318,'Commissary fund opening liability','Saldo inicial del pasivo del economato','fiduciary24'),
('CAT-04','2024','fiduciary additions',1697648,'Commissary fund additions','Entradas al fondo del economato','fiduciary24'),
('CAT-05','2024','fiduciary deductions',2677865,'Commissary fund disbursements','Desembolsos del fondo del economato','fiduciary24'),
('CAT-06','2024','ending liability',129101,'Commissary fund closing liability','Pasivo al cierre del fondo del economato','fiduciary24'),
('CAT-07','2024','restricted cash',39156,'Cash set aside for commissary balance','Efectivo reservado para el saldo del economato','audit24finding'),
('CAT-08','2024','receivable',89945,'Due from sheriff in commissary fund','Cuenta por cobrar al sheriff en el fondo del economato','balance24'),
('CAT-09','2024','payable',89945,'Sheriff recognizes the reciprocal payable','El sheriff registra la obligación correspondiente','note6'),
('CAT-10','2024','functional spending category',3534241,'Correctional Center expenditures classified as other','Gastos del centro penitenciario clasificados como otros','audit24'),
('CAT-11','2025','functional spending category',4858411,'Correctional Center expenditures classified as other','Gastos del centro penitenciario clasificados como otros','audit25'),
('CAT-12','2025','operating revenue',8934421,'Governmental correctional receipts','Ingresos públicos por servicios penitenciarios','audit25'),
('CAT-13','2025','operating revenue',1379551,'Combined telephone and commissary revenue','Ingresos conjuntos de telefonía y economato','audit25'),
('CAT-14','2020','budget variance',1919790,'Historical ICE pass-through identified in budget finding','El hallazgo presupuestario identifica el pago histórico de ICE a través del sheriff','ice_audit'),
('UNI-01','2024-11-05','authorization',320890.53,'Welfare-to-operations transfer authorized','Transferencia del fondo de bienestar al de operaciones autorizada','union'),
('WIN-01','2025','revenue reconciliation',64986367,'Correctional center prisoner maintenance receipts','Ingresos por manutención en el centro penitenciario','winnrecon'),
('WIN-02','2025','expenditure reconciliation',64986367,'Personnel and operating services reconciled to same total','Personal y servicios operativos suman el mismo total','winnrecon'),
('WIN-03','2025','sponsorship formula',None,'LaSalle Corrections VI, LLC sponsorship varies with detainee count','El pago de patrocinio de LaSalle Corrections VI, LLC depende del número de detenidos','winn'),
('RUS-01','2014','ownership disclosure',None,'Correct Solutions reported common ownership and management with LaSalle','Correct Solutions declaró que compartía propietarios y administración con LaSalle','ownership'),
('RUS-02','2014','ownership interests',None,'WMC Enterprises 50%, KPL 25%, Patrick H. Temple 25%','WMC Enterprises 50 %, KPL 25 %, Patrick H. Temple 25 %','ownership_members'),
('US-01','2025-01-20','executive direction',None,'Trump directed DHS to expand use of detention as permitted by law','Trump ordenó ampliar el uso de la detención en la medida permitida por la ley','order'),
('US-02','2025-07-04','national appropriation',45000000000,'ICE detention capacity through September 30, 2029','Plazas de detención de ICE hasta el 30 de septiembre de 2029','law'),
('LA-01','2025-12-03','budget authority',34000000,'ICE-origin funding via GOHSEP to Corrections for Camp 57','Fondos de ICE a través de GOHSEP al sistema penitenciario para el Campamento 57','budget'),
('LA-02','2025-08-29','reported monthly contract rate',949000,'Monthly base for first 208 places in LaSalle contract','Tarifa base mensual por las primeras 208 plazas en el contrato de LaSalle','contract'),
('US-03','2025-10 to 2026-04','average daily empty fixed beds',None,'9,733 empty fixed beds per day nationwide that ICE had to pay for','9.733 camas vacías por día en todo el país que ICE debía pagar','gao')]
for y,v in d['state_housing'].items():
    rows.append(('PAY-'+y,y,'state posted expenditure',v,'State housing by named sheriff payee'+(' (partial year)' if y=='2027' else ''),'Alojamiento estatal por beneficiario identificado'+(' (año parcial)' if y=='2027' else ''),'public'))
with (R/'claims.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.writer(f);w.writerow(['record_id','period','classification','amount_usd','en','es','source']);w.writerows([(*row[:-1],S[row[-1]]) for row in rows])
def build(es):
    t=lambda a,b: b if es else a
    def link(key):
        title=t(*titles[key]);return '<a href="'+escape(S[key],quote=True)+'">'+escape(title)+'</a>'
    def links(*keys):return '<p class="links">'+' '.join(link(k) for k in keys)+'</p>'
    def section(title,body):return '<section><h2>'+title+'</h2>'+body+'</section>'
    def para(a,b):return '<p>'+t(a,b)+'</p>'
    def table(head,vals):
        return '<div class="table"><table><thead><tr>'+''.join('<th scope="col">'+v+'</th>' for v in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+v+'</td>' for v in row)+'</tr>' for row in vals)+'</tbody></table></div>'
    yrfmt=lambda n: ('US$ '+format(n,',d').replace(',','.')) if es else ('$'+format(n,',d'))
    years=['2022','2023','2024','2025']
    el=table([t('Fiscal year','Ejercicio'),t('Government correctional receipts','Ingresos públicos penitenciarios'),t('Phone + commissary revenue','Telefonía + economato'),t('Two lines combined','Suma de ambas partidas')],[[y]+[yrfmt(d['fy'][y][k]) for k in ('government','phone_commissary','identified_revenue')] for y in years])
    parts=[section(t('Catahoula · Two sets of books','Catahoula · Dos cuentas distintas'),para('The sheriff records government housing receipts and telephone and store revenue in its operating accounts. A separate fund tracks money held for others. Those two annual revenue lines changed from $8,896,977 in FY2024 to $10,313,972 in FY2025.','El sheriff registra los ingresos públicos por alojamiento y los de telefonía y economato en sus cuentas operativas. Otro fondo registra dinero en custodia. Las dos partidas de ingresos pasaron de 8.896.977 dólares en 2024 a 10.313.972 en 2025.')+el+links('audit24','audit25')+table([t('FY2024 commissary fund','Fondo del economato de 2024'),t('Dollars','Dólares')],[[t(a,b),yrfmt(n)] for a,b,n in [('Opening liability','Pasivo inicial',1109318),('Additions','Entradas',1697648),('Disbursements','Desembolsos',2677865),('Closing liability','Pasivo final',129101)]])+para('At year end, $39,156 was cash and $89,945 was due from the sheriff. Note 6 records the other side of that debt. The auditor attributed the cash shortfall to overspending. The FY2025 report lists that finding as resolved. These statements do not separate family deposits from wages or list every payee.','Al cierre había 39.156 dólares en efectivo y 89.945 por cobrar al sheriff. La nota 6 registra la obligación correspondiente. La auditoría atribuyó el faltante de efectivo al exceso de gasto. El informe de 2025 da el hallazgo por resuelto. Los estados no desglosan los depósitos familiares y los salarios ni enumeran a todos los beneficiarios.')+links('fiduciary24','balance24','note6','audit24finding','resolved')+para('In the Correctional Center expenditure column, “other” rose from $3,534,241 to $4,858,411. An itemized general ledger and invoices would identify the vendors behind that category. State housing payments are another view of transactions that may already be included in operating receipts. Adding the two would double-count money.','En la columna de gastos del centro, «otros» subió de 3.534.241 a 4.858.411 dólares. El libro mayor detallado y las facturas permitirían identificar a los proveedores. Los pagos estatales por alojamiento pueden estar incluidos en los ingresos operativos. Sumarlos contaría dos veces parte del dinero.')+links('transactions','paymentdocs','public','photo_page'))]
    parts.append(section(t('What does the $200,000 threshold measure?','¿Cómo se aplica el umbral de 200.000 dólares?'),para('Louisiana’s general rule adds up a local public entity’s revenue and other funding sources for the fiscal year. At $200,000, it requires an annual financial review with an attestation report. An annual audit generally starts at $500,000. The law lists exceptions and gives the legislative auditor discretion to require an audit. Catahoula’s sheriff filed audits for both years shown here.','La regla general de Luisiana suma los ingresos y otras fuentes de financiación de una entidad pública local durante todo el ejercicio. A partir de 200.000 dólares exige una revisión financiera anual con un informe de atestación. Por regla general, a partir de 500.000 dólares exige una auditoría anual. La ley contempla excepciones y faculta al auditor legislativo para exigir una auditoría. El sheriff de Catahoula presentó auditorías en ambos ejercicios.')+'<p class="links"><a href="https://www.legis.la.gov/Legis/Law.aspx?d=84127">Louisiana R.S. 24:513(J)(1)(c)(ii)–(v)</a></p>'))
    parts.append(section(t('Louisiana · Follow the payee','Luisiana · Seguir al beneficiario'),para('Catahoula’s FY2020 auditor traced ICE payments through the sheriff to the prison. The $1,919,790 finding is the difference from budget. The finding gives no total for the transfers.','La auditoría de Catahoula de 2020 rastreó pagos de ICE al sheriff y de allí a la prisión. La cifra de 1.919.790 dólares corresponde a una diferencia presupuestaria. El hallazgo no cuantifica las transferencias.')+links('ice_audit','ice_contract')+para('In Union Parish, commissioners voted on November 5, 2024 to move $320,890.53 from inmate welfare to operations. In Winn Parish, the FY2025 reconciliation includes $64,986,367 on each side of the ledger. Personnel and benefits account for $10,941,638 and operating services for $54,044,729. A separate sponsorship payment depends on detainee count. Its amount is undisclosed in the cited note.','En Union Parish, la comisión aprobó el 5 de noviembre de 2024 transferir 320.890,53 dólares del fondo de bienestar de las personas presas al fondo operativo. En Winn Parish, la conciliación de 2025 registra 64.986.367 dólares por cada lado. El personal y las prestaciones suman 10.941.638 dólares y los servicios operativos, 54.044.729. Otro pago por patrocinio depende del número de detenidos. La nota no da su importe.')+links('union','monthly','winnrecon','winn')+para('In 2014, the phone provider Correct Solutions reported common ownership and management with LaSalle Corrections. The filing identifies three interests in Correct Solutions. WMC Enterprises held 50%, KPL held 25%, and Patrick H. Temple held 25%. A distribution ledger would be needed to trace a payment to an owner.','En 2014, la empresa de telefonía Correct Solutions declaró que compartía propietarios y administración con LaSalle Corrections. WMC Enterprises tenía el 50 % de Correct Solutions, KPL el 25 % y Patrick H. Temple el 25 %. Para rastrear un pago hasta un propietario se necesitaría el registro de distribuciones.')+links('ownership','ownership_members','ownership_docket')))
    parts.append(section(t('Trump and ICE · From a directive to a contract','Trump e ICE · De la orden al contrato'),para('On January 20, 2025, President Trump ordered DHS to expand detention within legal limits. Congress appropriated $45 billion that July for ICE detention capacity through September 2029. In Louisiana, a December 3 budget adjustment authorized $34 million for Camp 57 at Angola. The state budget office traces it from ICE through GOHSEP to Corrections.','El 20 de enero de 2025, Trump ordenó ampliar las detenciones dentro de los límites legales. En julio, el Congreso asignó 45.000 millones de dólares para plazas de ICE hasta septiembre de 2029. En Luisiana, un ajuste del 3 de diciembre autorizó 34 millones para el Campamento 57 en Angola. La oficina fiscal estatal rastreó la ruta desde ICE, pasando por GOHSEP, hasta el sistema penitenciario.')+links('order','law','budget')+table([t('FY2026 budget lines','Partidas presupuestarias de 2026'),t('Budgeted','Presupuesto')], [[t(a,b),yrfmt(n)] for a,b,n in [('Mobilization','Puesta en marcha',10000000),('Housing','Alojamiento',17398333),('Optional housing','Alojamiento opcional',5101667),('Detainee transport','Transporte de detenidos',779317),('Guard transport','Transporte de guardias',653585),('Meals','Comidas',67098),('Total','Total',34000000)]])+para('Axios obtained the state’s LaSalle contract and reported a $949,000 monthly base for the first 208 places. The budget is authority for several expense categories. The contract sets a rate. Actual payments for a given month require the invoices and reimbursement records.','Axios obtuvo el contrato con LaSalle e informó de una tarifa base mensual de 949.000 dólares por las primeras 208 plazas. El presupuesto autoriza varias categorías de gasto. El contrato fija una tarifa. Las facturas y los reembolsos permitirían establecer lo pagado cada mes.')+links('budget','contract')+para('Across the United States, GAO found that ICE had to pay for an average of 9,733 empty fixed beds a day from October 2025 through April 2026. The audit reports this figure nationally.','En todo Estados Unidos, la GAO determinó que ICE debía pagar en promedio 9.733 camas vacías al día entre octubre de 2025 y abril de 2026. La cifra corresponde al país entero.')+links('gao')))
    parts.append(section(t('Download the evidence','Descargar la documentación'),links('claims','transactions','paymentdocs','primary','raw','local','fullarchive')+'<p><a href="figures.json">'+t('Full account and route data (JSON)','Datos completos de cuentas y rutas (JSON)')+'</a> · <a href="https://github.com/PrisonRecords/prisonrecords.github.io/tree/main/evidence-library">'+t('Search and download the full project catalog','Consultar y descargar el catálogo completo del proyecto')+'</a></p>'))
    title=t('Who pays for a prison bed?','¿Quién paga una plaza de prisión?')
    return f"""<!doctype html><html lang="{t('en','es')}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · Prison Records</title><link rel="stylesheet" href="dossier.css"><body><main><nav><a href="{t('/','/es.html')}">Prison Records</a><span><a href="./" lang="en">English</a> / <a href="es.html" lang="es">Español</a></span></nav><header><small>{t('PUBLIC FINANCIAL RECORDS','DOCUMENTOS FINANCIEROS PÚBLICOS')}</small><h1>{title}</h1><p>{t('Read the operating statement, follow a payment to its named recipient, and check what the contract buys.','Lee el estado de ingresos, sigue el pago hasta su destinatario y comprueba qué cubre el contrato.')}</p></header>{''.join(parts)}</main></body></html>"""
(R/'index.html').write_text(build(False),'utf8')
(R/'es.html').write_text(build(True),'utf8')
