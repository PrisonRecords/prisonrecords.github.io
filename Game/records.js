/* Game of Loans — real-record layer (0.8.0).
 * Every figure here was checked against the linked primary source on 7 Dec 2026,
 * except where a label says "per PrisonRecords" (summed or compiled by the investigation).
 * Records explain the satire; they never become game-ledger numbers.
 */
(function(){
"use strict";
const D=window.GOL_DATA;if(!D)return;
const tr=D.tr;
const SRC={
 jena:{label:tr("PrisonRecords — Jena district accounts, 2010–2025","PrisonRecords — cuentas del distrito de Jena, 2010–2025"),url:"https://prisonrecords.github.io/Pipeline/Intermediary%20contracts/LaSalle%20district%20ICE%20fund%20by%20year/contract-and-accounts/index.html"},
 jenaContract:{label:tr("ICE–district services contract §§7–9","Contrato de servicios ICE–distrito §§7–9"),url:"https://www.ice.gov/doclib/foia/isa/lasalledetentionfacilityla-igsa07-0015.pdf#page=57"},
 rs824:{label:tr("Louisiana R.S. 15:824 — official text","Luisiana R.S. 15:824 — texto oficial"),url:"https://legis.la.gov/Legis/Law.aspx?d=79341"},
 gao27:{label:tr("GAO-27-108665, November 19, 2026","GAO-27-108665, 19 de noviembre de 2026"),url:"https://files.gao.gov/reports/GAO-27-108665/index.html"},
 gao26:{label:tr("GAO-26-108886, June 9, 2026","GAO-26-108886, 9 de junio de 2026"),url:"https://files.gao.gov/reports/GAO-26-108886/index.html"},
 oig:{label:tr("DHS OIG-23-18, Richwood, pp. 20–21","DHS OIG-23-18, Richwood, pp. 20–21"),url:"https://www.oig.dhs.gov/sites/default/files/assets/2023-03/OIG-23-18-Mar23.pdf#page=20"},
 cat24h:{label:tr("Catahoula sheriff FY2024 audit, Statement H (PDF p. 20)","Auditoría 2024 del sheriff de Catahoula, Estado H (PDF p. 20)"),url:"https://app.lla.state.la.us/publicreports.nsf/0/7a97d8020bafb0e986258c03004ef31b/%24file/0000684f.pdf#page=20"},
 cat24f:{label:tr("FY2024 findings 2024-1 and 2024-2 (PDF p. 63)","Hallazgos 2024-1 y 2024-2 (PDF p. 63)"),url:"https://app.lla.state.la.us/publicreports.nsf/0/7a97d8020bafb0e986258c03004ef31b/%24file/0000684f.pdf#page=63"},
 cat23f:{label:tr("FY2023 findings 2023-1 and 2023-2 (PDF p. 63)","Hallazgos 2023-1 y 2023-2 (PDF p. 63)"),url:"https://app.lla.state.la.us/PublicReports.nsf/0/9FB38FDB8D278C8086258A6D00711442/$FILE/00003331.pdf#page=63"},
 act5:{label:tr("Act 5 of 2025 (SB 151), enrolled text","Ley 5 de 2025 (SB 151), texto final"),url:"https://www.legis.la.gov/legis/ViewDocument.aspx?d=1426415"},
 act5bill:{label:tr("SB 151 history — signed June 11, 2025","Historial de SB 151 — firmada el 11 de junio de 2025"),url:"https://www.legis.la.gov/Legis/BillInfo.aspx?i=248568"},
 proc:{label:tr("PrisonRecords — procurement screen","PrisonRecords — revisión de contratos"),url:"https://github.com/PrisonRecords/prisonrecords.github.io/blob/5f5782b686d7461d8812669ff239867213bab880/oversight/evidence/procurement/METHODS_AND_FINDINGS.md"},
 camp57:{label:tr("Camp 57 agreement, Aug. 29, 2025, §6 (p. 6)","Acuerdo del Campamento 57, 29 ago. 2025, §6 (p. 6)"),url:"https://s3.documentcloud.org/documents/28538069/camp-57-contract.pdf#page=6"},
 camp57pay:{label:tr("PrisonRecords — ICE contracts and state payments","PrisonRecords — contratos de ICE y pagos estatales"),url:"https://prisonrecords.github.io/Pipeline/ICE%20and%20federal%20funding/ICE%20contracts%20and%20payments/index.html"},
 law45:{label:tr("P.L. 119-21 §90003","P.L. 119-21 §90003"),url:"https://www.govinfo.gov/content/pkg/PLAW-119publ21/pdf/PLAW-119publ21.pdf#page=288"},
 crew:{label:tr("CREW, July 21, 2026","CREW, 21 de julio de 2026"),url:"https://www.citizensforethics.org/reports-investigations/crew-investigations/trump-has-made-29-private-prison-stock-trades-since-taking-office/"},
 ptr:{label:tr("President's transaction report, Sept. 8, 2026, p. 12","Informe de transacciones del presidente, 8 sept. 2026, p. 12"),url:"https://www.whitehouse.gov/wp-content/uploads/2026/09/President-Donald-J.-Trump-Periodic-Transaction-Report-09.08.26.pdf#page=12"},
 jackson:{label:tr("Louisiana Illuminator / The Appeal, Mar. 16, 2024 (Jackson Parish)","Louisiana Illuminator / The Appeal, 16 mar. 2024 (Jackson)"),url:"https://lailluminator.com/2024/03/16/kids-louisiana-jail/"},
 washpar:{label:tr("Bogalusa Daily News editorial, Aug. 31, 2024 (Washington Parish)","Editorial del Bogalusa Daily News, 31 ago. 2024 (Washington)"),url:"https://www.mthermonwebtv.com/2024/08/a-look-inside-washington-parish-jail.html"},
 rs764:{label:tr("Louisiana R.S. 15:764 — jail overcrowding","R.S. 15:764 de Luisiana — hacinamiento carcelario"),url:"https://legis.la.gov/Legis/Law.aspx?d=79323"},
 orleans:{label:tr("Jones v. Gusman, E.D. La., Aug. 13, 2014, p. 3","Jones v. Gusman, E.D. La., 13 ago. 2014, p. 3"),url:"https://cases.justia.com/federal/district-courts/louisiana/laedce/2:2012cv00859/150089/738/0.pdf#page=3"},
 gaps:{label:tr("PrisonRecords — open evidence questions","PrisonRecords — preguntas abiertas"),url:"https://prisonrecords.github.io/Pipeline/Reconciliation%20and%20gaps/Evidence%20questions/index.html"}
};
const R=(o)=>Object.assign({record:true},o);
Object.assign(D.hints,{
 "rec-passthrough":R({
  question:tr("Can a public body wear the company hat?","¿Puede un organismo público ponerse el sombrero de empresa?"),
  context:tr("LaSalle Economic Development District, Jena, Louisiana · audited statements 2010–2025, summed per PrisonRecords","Distrito de Desarrollo Económico de LaSalle, Jena, Luisiana · estados auditados 2010–2025, sumados por PrisonRecords"),
  stats:[
   {value:tr("$548,751,563","$548,751,563"),label:tr("from ICE into the district's ICE fund","de ICE al fondo ICE del distrito")},
   {value:tr("$548,722,056","$548,722,056"),label:tr("paid on to The GEO Group for the detention center","pagados a The GEO Group por el centro de detención")},
   {value:tr("$2,680,000","$2,680,000"),label:tr("fees GEO paid the district for administering the deal","comisiones que GEO pagó al distrito por administrar el acuerdo")}
  ],
  text:tr("ICE pays a public district. The district pays the private operator what it receives from ICE, and the operator pays the district a fee. On paper ICE contracts with a public body; in the books, 99.99% of the money passes straight through to the company. The hat changes who signs, not where the money ends up.","ICE paga a un distrito público. El distrito paga al operador privado lo que recibe de ICE, y el operador paga al distrito una comisión. En el papel, ICE contrata con un organismo público; en las cuentas, el 99.99% del dinero pasa directamente a la empresa. El sombrero cambia quién firma, no adónde llega el dinero."),
  sources:[SRC.jena,SRC.jenaContract]
 }),
 "rec-rates":R({
  question:tr("What is one person in a bed worth?","¿Cuánto vale una persona en una cama?"),
  context:tr("Louisiana R.S. 15:824 · GAO-27-108665: median daily cost per detained person, fiscal year 2025","R.S. 15:824 de Luisiana · GAO-27-108665: costo diario mediano por persona detenida, año fiscal 2025"),
  compare:{unit:tr("Paid per person, per day","Pago por persona y por día"),rows:[
   {label:tr("State prisoner in a Louisiana parish jail","Preso estatal en una cárcel parroquial de Luisiana"),amount:26.39,display:tr("$26.39","$26.39")},
   {label:tr("ICE detainee — state or local agreement (high end)","Detenido de ICE — acuerdo estatal o local (máximo)"),amount:103,display:tr("$85–$103","$85–$103")},
   {label:tr("ICE detainee — privately operated facility (median)","Detenido de ICE — centro privado (mediana)"),amount:151,display:tr("$151","$151")},
   {label:tr("ICE detainee — Bureau of Prisons facility (median)","Detenido de ICE — centro de la Oficina de Prisiones (mediana)"),amount:180,display:tr("$180","$180")}
  ]},
  text:tr("The same bed earns several times more holding an ICE detainee than a state prisoner. A hundred beds at the state rate bring in $2,639 a day; at the private ICE median, $15,100. GAO notes that services, standards and location also affect rates. The incentive is not a secret; it is the price list.","La misma cama rinde varias veces más con un detenido de ICE que con un preso estatal. Cien camas a la tarifa estatal generan $2,639 al día; a la mediana privada de ICE, $15,100. La GAO señala que los servicios, las normas y la ubicación también influyen. El incentivo no es un secreto: es la lista de precios."),
  sources:[SRC.rs824,SRC.gao27]
 }),
 "rec-guarantee":R({
  question:tr("Do empty beds get paid?","¿Se pagan las camas vacías?"),
  context:tr("DHS Inspector General OIG-23-18 (Feb. 28, 2023), Richwood Correctional Center, Monroe, Louisiana · GAO-27-108665","Inspector General de DHS OIG-23-18 (28 feb. 2023), Centro Correccional de Richwood, Monroe, Luisiana · GAO-27-108665"),
  stats:[
   {value:tr("677","677"),label:tr("detainees ICE guaranteed to pay for, filled or not","detenidos que ICE garantizó pagar, ocupados o no")},
   {value:tr("$95 / $55","$95 / $55"),label:tr("per person per day up to the guarantee / above it","por persona y día hasta la garantía / por encima")},
   {value:tr("$8.5M+","$8.5 millones+"),label:tr("paid for unused space, July 1, 2021 – June 20, 2022","pagados por espacio sin usar, 1 jul. 2021 – 20 jun. 2022")}
  ],
  text:tr("In 10 of those 12 months Richwood held fewer people than ICE paid for. On April 29, 2022, ICE itself cut the allowable capacity from 821 to 660 because there were too few toilets, sinks and showers: 17 below the number it was still paying for. Nationally, GAO counted a daily average of 9,733 empty beds ICE was required to pay for from October 2025 to April 2026.","En 10 de esos 12 meses Richwood tuvo menos personas de las que ICE pagaba. El 29 de abril de 2022, la propia ICE redujo la capacidad permitida de 821 a 660 por falta de inodoros, lavabos y duchas: 17 por debajo de lo que seguía pagando. A nivel nacional, la GAO contó un promedio diario de 9,733 camas vacías que ICE debía pagar entre octubre de 2025 y abril de 2026."),
  sources:[SRC.oig,SRC.gao27]
 }),
 "rec-commissary":R({
  question:tr("Where does the commissary money go?","¿Adónde va el dinero de la tienda?"),
  context:tr("Catahoula Parish Sheriff · audited statements, year ended June 30, 2024","Sheriff de la parroquia de Catahoula · estados auditados, año terminado el 30 de junio de 2024"),
  stats:[
   {value:tr("$1,697,648","$1,697,648"),label:tr("commissary money in","entradas de la tienda")},
   {value:tr("$2,677,865","$2,677,865"),label:tr("commissary money out","salidas de la tienda")},
   {value:tr("$89,945","$89,945"),label:tr("short of what inmates were owed","faltante frente a lo que se debía a los presos")}
  ],
  text:tr("In one year the commissary fund paid out almost a million dollars more than it took in, and the balance it held fell from $1,109,318 to $129,101. Inmates' own balances, money their families deposit, totalled $129,101, but only $39,156 was set aside to cover them. The auditor's stated cause: \"overspending in the commissary fund.\" The office said it would set aside money from future commissary sales.","En un año el fondo de la tienda pagó casi un millón de dólares más de lo que recibió, y el saldo que mantenía bajó de $1,109,318 a $129,101. Los saldos de los presos, dinero que depositan sus familias, sumaban $129,101, pero solo había $39,156 reservados para cubrirlos. La causa según el auditor: «gasto excesivo en el fondo de la tienda». La oficina dijo que reservaría dinero de las ventas futuras."),
  sources:[SRC.cat24h,SRC.cat24f]
 }),
 "rec-audit":R({
  question:tr("What did the real auditors find?","¿Qué encontraron los auditores reales?"),
  context:tr("Catahoula Parish Sheriff · independent audits for fiscal years 2023 and 2024","Sheriff de la parroquia de Catahoula · auditorías independientes de 2023 y 2024"),
  stats:[
   {value:tr("$3,296,966","$3,296,966"),label:tr("spent over budget in FY2024 (28.7%)","gastado por encima del presupuesto en 2024 (28.7%)")},
   {value:tr("$1,100,000","$1,100,000"),label:tr("real estate bought in FY2023 without the required appraisal","inmueble comprado en 2023 sin la tasación obligatoria")}
  ],
  text:tr("Finding 2024-1: the office overspent its budget by 28.7% because it \"did not correctly budget the Correctional Center's expenses.\" Findings 2023-1 and 2023-2: it bought $1,100,000 of real estate without an appraisal, through a lease-purchase entered without State Bond Commission approval. Each finding comes with a promise to do better next year. An audit records the problem; by itself it recovers nothing and penalizes no one.","Hallazgo 2024-1: la oficina superó su presupuesto en un 28.7% porque «no presupuestó correctamente los gastos del Centro Correccional». Hallazgos 2023-1 y 2023-2: compró un inmueble de $1,100,000 sin tasación, mediante un arrendamiento con opción de compra firmado sin aprobación de la Comisión Estatal de Bonos. Cada hallazgo viene con la promesa de mejorar el año siguiente. Una auditoría registra el problema; por sí sola no recupera nada ni sanciona a nadie."),
  sources:[SRC.cat24f,SRC.cat23f]
 }),
 "rec-threshold":R({
  question:tr("What happens when the no-bid limit doubles?","¿Qué pasa cuando se duplica el límite sin licitación?"),
  context:tr("Louisiana Act 5 of 2025 (SB 151), effective June 11, 2025 · R.S. 39:1621","Ley 5 de Luisiana de 2025 (SB 151), vigente desde el 11 de junio de 2025 · R.S. 39:1621"),
  stats:[
   {value:tr("$75,000 → $150,000","$75,000 → $150,000"),label:tr("state consulting contracts that can skip competitive bidding, per 12 months","contratos de consultoría que pueden evitar la licitación, por 12 meses")},
   {value:tr("$50,000 → $150,000","$50,000 → $150,000"),label:tr("threshold for publicly advertising a request for proposals","umbral para anunciar públicamente una solicitud de propuestas")},
   {value:tr("2 × $149,999","2 × $149,999"),label:tr("2026 state contracts listed one dollar under the new limit, for 365 days (per PrisonRecords)","contratos estatales de 2026 a un dólar del nuevo límite, por 365 días (según PrisonRecords)")}
  ],
  text:tr("Below the line, an agency can hand out a consulting contract without competition. In January–May 2026, contract-report rows in the new $75,000–$150,000 band rose to 22 of 206, from 4 of 287 in the same months of 2025. Nicholls State University's $149,999 contract is listed as noncompetitive in the state contract portal. At the Department of Health, three state payments add up to exactly $149,999; the payment records do not cite the contract number (per PrisonRecords). A count does not show how each contract was chosen; it shows where to look next.","Por debajo del límite, una agencia puede adjudicar un contrato de consultoría sin competencia. Entre enero y mayo de 2026, las filas de contratos en la nueva franja de $75,000 a $150,000 subieron a 22 de 206, frente a 4 de 287 en los mismos meses de 2025. El contrato de $149,999 de la Universidad Estatal Nicholls figura como no competitivo en el portal estatal de contratos. En el Departamento de Salud, tres pagos estatales suman exactamente $149,999; los registros de pago no citan el número de contrato (según PrisonRecords). Un recuento no demuestra cómo se eligió cada contrato; indica dónde mirar."),
  sources:[SRC.act5,SRC.act5bill,SRC.proc]
 }),
 "rec-camp57":R({
  question:tr("What does a guaranteed contract look like?","¿Cómo es un contrato garantizado?"),
  context:tr("Louisiana DPS&C cooperative endeavor agreement with ICE 47 Processing Center LLC (\"Camp 57\"), Aug. 29, 2025","Acuerdo de cooperación del DPS&C de Luisiana con ICE 47 Processing Center LLC («Campamento 57»), 29 ago. 2025"),
  stats:[
   {value:tr("$949,000","$949,000"),label:tr("fixed fee every month: 208 detainees × $150 a day, filled or not","cuota fija mensual: 208 detenidos × $150 al día, ocupados o no")},
   {value:tr("$125","$125"),label:tr("per person per day above 208","por persona y día por encima de 208")},
   {value:tr("$15,428,097","$15,428,097"),label:tr("paid by the state to ICE 47 through 10 payment documents, FY2026–27 (per PrisonRecords)","pagados por el estado a ICE 47 en 10 documentos, años 2026–27 (según PrisonRecords)")}
  ],
  text:tr("The contract is contingent on the governor's homeland security office (GOHSEP) securing an agreement with ICE. Project revenues go into a state-managed bank account, and the state pays the company within 14 days of receiving them from GOHSEP. The fixed fee works like Richwood's guarantee: the company is paid for 208 full beds every month, whether or not 208 people are there.","El contrato depende de que la oficina de seguridad nacional del gobernador (GOHSEP) consiga un acuerdo con ICE. Los ingresos del proyecto entran en una cuenta bancaria administrada por el estado, que paga a la empresa en los 14 días siguientes a recibirlos de GOHSEP. La cuota fija funciona como la garantía de Richwood: la empresa cobra 208 camas llenas cada mes, haya o no 208 personas."),
  sources:[SRC.camp57,SRC.camp57pay]
 }),
 "rec-overcrowd":R({
  question:tr("Who pays for overcrowding?","¿Quién paga el hacinamiento?"),
  context:tr("Jackson Parish Sheriff's Office contract with the state Office of Juvenile Justice (Sept. 2023) · Washington Parish jail (Aug. 2024) · Louisiana R.S. 15:764","Contrato de la Oficina del Sheriff de Jackson con la Oficina de Justicia Juvenil del estado (sept. 2023) · cárcel de Washington (ago. 2024) · R.S. 15:764 de Luisiana"),
  stats:[
   {value:tr("$143 → $250","$143 → $250"),label:tr("per bed per day: the 30 reserved beds, paid even if empty → each bed beyond them (Jackson Parish)","por cama y día: las 30 camas reservadas, pagadas aunque estén vacías → cada cama adicional (Jackson)")},
   {value:tr("212 / 144","212 / 144"),label:tr("people held / design capacity at the Washington Parish jail; many slept on concrete floors","personas retenidas / capacidad de diseño en la cárcel de Washington; muchas dormían en el piso de concreto")},
   {value:tr("7 days","7 días"),label:tr("over design capacity before Louisiana law requires the sheriff to notify officials in writing","por encima de la capacidad antes de que la ley obligue al sheriff a avisar por escrito")}
  ],
  text:tr("Firsthand account: someone who spent close to a decade in the system heard staff say it over and over, along with \"You'll be okay,\" \"It's only temporary\" and \"Should've thought about that before you did what you did.\" Overcrowding was a problem about half the time; people without a bed were not turned away but put on the floor for a few days. In the records: Children held at the Jackson Parish Jail reported sleeping on a thin mattress on the floor with a blanket and no pillow, while the contract paid $250 a day for every bed beyond the 30 reserved. Above a guarantee, every extra person still pays: $55 a day at Richwood, $125 at Camp 57. Louisiana law treats crowding as paperwork: after seven days over capacity the sheriff notifies judges and officials, and after seven more declares an emergency. In Orleans Parish a federal court recorded people sleeping on the floor because they were not given mattresses. Washington Parish's sheriff put it the other way: punishment \"is supposed to be the restriction of movement, not living in inhumane conditions.\"","Testimonio de primera mano: alguien que pasó casi una década en el sistema oyó al personal decirlo una y otra vez, junto con «Vas a estar bien», «Es solo temporal» y «Lo hubieras pensado antes de hacer lo que hiciste». El hacinamiento era un problema aproximadamente la mitad del tiempo; a quien no tenía cama no lo rechazaban: lo ponían en el piso unos días. En los documentos: Niños retenidos en la cárcel de Jackson dijeron que dormían en un colchón delgado en el piso, con una manta y sin almohada, mientras el contrato pagaba $250 al día por cada cama más allá de las 30 reservadas. Por encima de una garantía, cada persona extra sigue pagando: $55 al día en Richwood, $125 en el Campamento 57. La ley de Luisiana trata el hacinamiento como un trámite: tras siete días por encima de la capacidad, el sheriff avisa a jueces y funcionarios, y tras siete más declara una emergencia. En Orleans, un tribunal federal registró personas durmiendo en el piso porque no les daban colchones. El sheriff de Washington lo dijo al revés: el castigo «debe ser la restricción del movimiento, no vivir en condiciones inhumanas»."),
  sources:[SRC.jackson,SRC.washpar,SRC.rs764,SRC.orleans,SRC.oig,SRC.camp57]
 }),
 "rec-federal":R({
  question:tr("$45 billion: where is it so far?","$45 mil millones: ¿dónde están hasta ahora?"),
  context:tr("P.L. 119-21 §90003 · GAO-27-108665","P.L. 119-21 §90003 · GAO-27-108665"),
  stats:[
   {value:tr("$45B","$45 mil millones"),label:tr("added for ICE detention capacity, available through Sept. 2029","añadidos para capacidad de detención de ICE, disponibles hasta sept. 2029")},
   {value:tr("~$10B","~$10 mil millones"),label:tr("obligated by the end of fiscal year 2026","comprometidos al cierre del año fiscal 2026")},
   {value:tr("$2.2B","$2,200 millones"),label:tr("for four existing detention facilities ICE bought","por cuatro centros de detención existentes que compró ICE")}
  ],
  text:tr("ICE's spending plan still assumed over $38 billion in planned obligations for fiscal 2026, which GAO called no longer realistic. ICE also spent about $1.07 billion to acquire 11 warehouses, most of which it plans to sell. A vote makes money available; it does not show where each dollar goes.","El plan de gasto de ICE aún suponía más de $38 mil millones en compromisos para 2026, algo que la GAO consideró ya poco realista. ICE también gastó unos $1,070 millones en adquirir 11 almacenes, la mayoría de los cuales planea vender. Una votación pone el dinero a disposición; no muestra adónde va cada dólar."),
  sources:[SRC.law45,SRC.gao27]
 }),
 "rec-president":R({
  question:tr("Who gains when detention grows?","¿Quién gana cuando crece la detención?"),
  context:tr("GAO-26-108886 · GAO-27-108665 · CREW, July 21, 2026","GAO-26-108886 · GAO-27-108665 · CREW, 21 de julio de 2026"),
  stats:[
   {value:tr("39,314 → 67,204","39,314 → 67,204"),label:tr("people in ICE detention on an average day, Jan. 20, 2025 → Apr. 1, 2026 (+71%)","personas detenidas por ICE en un día promedio, 20 ene. 2025 → 1 abr. 2026 (+71%)")},
   {value:tr("46,688","46,688"),label:tr("fixed beds ICE committed to pay for, across 64 facilities (Apr. 2026)","camas fijas que ICE se comprometió a pagar en 64 centros (abr. 2026)")},
   {value:tr("30","30"),label:tr("private-prison stock trades reported by the president through July 29, 2026: $282,030–$1,005,000 (29 through July 21, per CREW)","operaciones con acciones de prisiones privadas declaradas por el presidente hasta el 29 jul. 2026: $282,030–$1,005,000 (29 hasta el 21 jul., según CREW)")}
  ],
  text:tr("The president ordered detention expanded on his first day in office. His brokers' first purchases of CoreCivic and GEO Group stock came on the tenth day of his term. The Trump Organization says outside brokers make those decisions; CREW notes he has not used a blind trust. The records show the timing and the amounts. They do not show who directed each trade or what it earned.","El presidente ordenó ampliar la detención en su primer día. Las primeras compras de acciones de CoreCivic y GEO Group de sus corredores llegaron en el décimo día de su mandato. La Organización Trump dice que corredores externos toman esas decisiones; CREW señala que no usa un fideicomiso ciego. Los documentos muestran las fechas y los montos. No muestran quién ordenó cada operación ni cuánto ganó."),
  sources:[SRC.gao26,SRC.gao27,SRC.crew,SRC.ptr]
 })
});
D.trail=[
 {rank:5,step:tr("Washington → ICE","Washington → ICE"),value:tr("$45 billion","$45 mil millones"),text:tr("added for ICE detention capacity in July 2025, available through September 2029. About $10 billion was obligated by the end of fiscal 2026.","añadidos para capacidad de detención de ICE en julio de 2025, disponibles hasta septiembre de 2029. Unos $10 mil millones estaban comprometidos al cierre de 2026."),sources:[SRC.law45,SRC.gao27]},
 {rank:6,step:tr("ICE → beds, used or not","ICE → camas, usadas o no"),value:tr("46,688 fixed beds","46,688 camas fijas"),text:tr("committed across 64 facilities by April 2026. On an average day from October 2025 to April 2026, 9,733 of the beds ICE paid for were empty.","comprometidas en 64 centros hasta abril de 2026. En un día promedio entre octubre de 2025 y abril de 2026, 9,733 de las camas pagadas estaban vacías."),sources:[SRC.gao27]},
 {rank:1,step:tr("Guarantees → empty beds paid","Garantías → camas vacías pagadas"),value:tr("$8.5 million+","más de $8.5 millones"),text:tr("paid for unused space at Richwood in 12 months, under a guarantee of 677 detainees at $95 a day.","pagados por espacio sin usar en Richwood en 12 meses, con una garantía de 677 detenidos a $95 al día."),sources:[SRC.oig]},
 {rank:1,step:tr("Crowding → more money","Hacinamiento → más dinero"),value:tr("$143 → $250","$143 → $250"),text:tr("per bed per day in Jackson Parish's 2023 juvenile contract: 30 reserved beds paid even if empty, $250 for each bed beyond them, while children reported sleeping on a thin mattress on the floor.","por cama y día en el contrato juvenil de Jackson de 2023: 30 camas reservadas pagadas aunque estén vacías, $250 por cada cama adicional, mientras los niños dormían en un colchón delgado en el piso."),sources:[SRC.jackson]},
 {rank:0,step:tr("ICE → a public middleman","ICE → un intermediario público"),value:tr("$548,751,563","$548,751,563"),text:tr("from ICE to the LaSalle Economic Development District, 2010–2025. The district passed $548,722,056 to The GEO Group and kept $2,680,000 in fees.","de ICE al Distrito de Desarrollo Económico de LaSalle, 2010–2025. El distrito pasó $548,722,056 a The GEO Group y se quedó $2,680,000 en comisiones."),sources:[SRC.jena]},
 {rank:4,step:tr("State → private company","Estado → empresa privada"),value:tr("$949,000 a month","$949,000 al mes"),text:tr("Camp 57's fixed fee to ICE 47 Processing Center LLC, as if 208 beds were always full, plus $125 a day for each person above 208.","cuota fija del Campamento 57 a ICE 47 Processing Center LLC, como si 208 camas estuvieran siempre llenas, más $125 al día por cada persona por encima de 208."),sources:[SRC.camp57,SRC.camp57pay]},
 {rank:1,step:tr("Families → the commissary","Familias → la tienda"),value:tr("$2,677,865","$2,677,865"),text:tr("paid out of Catahoula's commissary fund in FY2024, against $1,697,648 taken in. Inmates' balances ended $89,945 short of the cash set aside for them.","salió del fondo de la tienda de Catahoula en 2024, frente a $1,697,648 de entradas. A los saldos de los presos les faltaron $89,945 de efectivo reservado."),sources:[SRC.cat24h,SRC.cat24f]},
 {rank:2,step:tr("Oversight → a finding","Supervisión → un hallazgo"),value:tr("$3,296,966","$3,296,966"),text:tr("Catahoula's FY2024 overspending (28.7%) because correctional-center costs were not budgeted correctly. The audit records it; it does not recover it.","sobregasto de Catahoula en 2024 (28.7%) por no presupuestar bien los costos del centro correccional. La auditoría lo registra; no lo recupera."),sources:[SRC.cat24f]},
 {rank:3,step:tr("The rules → looser","Las reglas → más laxas"),value:tr("$75,000 → $150,000","$75,000 → $150,000"),text:tr("Act 5 of 2025 doubled the limit for state consulting contracts awarded without competition. Two 2026 contracts list $149,999; the state portal marks one of them noncompetitive.","la Ley 5 de 2025 duplicó el límite de los contratos de consultoría sin competencia. Dos contratos de 2026 figuran por $149,999; el portal estatal marca uno como no competitivo."),sources:[SRC.act5,SRC.proc]},
 {rank:6,step:tr("Owners → ?","Dueños → ?"),value:tr("The trail stops","El rastro se detiene"),text:tr("Private operators' payments to their owners are not public records, and officials' disclosures list interests, not payments. What is public: the president reported 30 private-prison stock trades worth $282,030–$1,005,000 through July 29, 2026.","los pagos de los operadores privados a sus dueños no son públicos, y las declaraciones de los funcionarios listan intereses, no pagos. Lo público: el presidente declaró 30 operaciones con acciones de prisiones privadas por $282,030–$1,005,000 hasta el 29 jul. 2026."),sources:[SRC.ptr,SRC.crew,SRC.gaps],stop:true}
];
})();
