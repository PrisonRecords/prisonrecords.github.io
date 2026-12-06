"use strict";
const localMapSources = {
  "https://prisonrecords.github.io/oversight/evidence/procurement/METHODS_AND_FINDINGS.md": "oversight/evidence/procurement/METHODS_AND_FINDINGS.md",
  "https://prisonrecords.github.io/oversight/evidence/procurement/public_matched_candidates_v2.csv": "oversight/evidence/procurement/public_matched_candidates_v2.csv",
  "https://prisonrecords.github.io/records/evidence-20261205/README.md": "records/evidence-20261205/README.md",
  "https://prisonrecords.github.io/records/evidence-20261205/ledd-annual.csv": "records/evidence-20261205/ledd-annual.csv",
  "https://prisonrecords.github.io/records/financial-flows/": "records/financial-flows/index.html",
  "https://prisonrecords.github.io/records/financial-flows/index.html": "records/financial-flows/index.html",
  "https://prisonrecords.github.io/records/mechanisms/": "records/mechanisms/index.html",
  "https://prisonrecords.github.io/records/mechanisms/#accounts": "records/mechanisms/index.html#accounts",
  "https://prisonrecords.github.io/records/mechanisms/#companies": "records/mechanisms/index.html#companies",
  "https://prisonrecords.github.io/records/mechanisms/#funding": "records/mechanisms/index.html#funding",
  "https://prisonrecords.github.io/records/mechanisms/#interstate": "records/mechanisms/index.html#interstate",
  "https://prisonrecords.github.io/records/mechanisms/#law": "records/mechanisms/index.html#law",
  "https://prisonrecords.github.io/records/mechanisms/#prisons": "records/mechanisms/index.html#prisons",
  "https://prisonrecords.github.io/records/mechanisms/catahoula-funding/audited-reconstruction.csv": "records/mechanisms/catahoula-funding/audited-reconstruction.csv",
  "https://prisonrecords.github.io/records/mechanisms/catahoula-funding/index.html": "records/mechanisms/catahoula-funding/index.html",
  "https://prisonrecords.github.io/records/mechanisms/catahoula-funding/peer-summary.json": "records/mechanisms/catahoula-funding/peer-summary.json",
  "https://prisonrecords.github.io/records/mechanisms/catahoula-funding/sheriff-payee-comparison.csv": "records/mechanisms/catahoula-funding/sheriff-payee-comparison.csv",
  "https://prisonrecords.github.io/records/union-parish/#caldwell-books": "records/union-parish/index.html#caldwell-books",
  "https://prisonrecords.github.io/records/union-parish/#edwards": "records/union-parish/index.html#edwards",
  "https://prisonrecords.github.io/records/union-parish/#four-parishes": "records/union-parish/index.html#four-parishes",
  "https://prisonrecords.github.io/records/union-parish/#funds": "records/union-parish/index.html#funds",
  "https://prisonrecords.github.io/records/union-parish/#richwood": "records/union-parish/index.html#richwood",
  "https://prisonrecords.github.io/records/union-parish/#state-payments": "records/union-parish/index.html#state-payments",
  "https://prisonrecords.github.io/records/union-parish/catahoula-edwards.json": "records/union-parish/catahoula-edwards.json",
  "https://prisonrecords.github.io/records/union-parish/catahoula-payments.json": "records/union-parish/catahoula-payments.json",
  "https://prisonrecords.github.io/records/union-parish/financial-visibility.json": "records/union-parish/financial-visibility.json",
  "https://prisonrecords.github.io/records/union-parish/ownership.json": "records/union-parish/ownership.json",
  "https://prisonrecords.github.io/records/union-parish/richwood.json": "records/union-parish/richwood.json"
};
window.mapSourceTarget = function (s) {
  return s.local || localMapSources[s.url] || s.url;
};

const preservedCrclUrl="https://www.dhs.gov/sites/default/files/2024-04/24_0208_crcl_ice-south-louisiana-processing-center-close-summary_508.pdf";
localMapSources[preservedCrclUrl]="../Parishes/Evangeline%20Parish/South%20Louisiana%20ICE%20Processing%20Center%20-%20South%20Louisiana%20Detention%20Center/Evidence%20gaps/DHS%20CRCL%20South%20Louisiana%20response%202024-02-08.pdf";
localMapSources[preservedCrclUrl+"#page=1"]=localMapSources[preservedCrclUrl]+"#page=1";

Object.assign(localMapSources,{"https://legis.state.la.us/Legis/BillInfo.aspx?i=250270": "https://www.legis.la.gov/Legis/BillInfo.aspx?i=250270", "https://www.capitol.tn.gov/Archives/Joint/committees/gov-opps/jud/Department%20of%20Correction.pdf#page=12": "https://digitalcommons.memphis.edu/govpubs-tn-comptroller-performance-audit-reports/34/"});
