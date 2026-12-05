from pathlib import Path
import csv,json,hashlib,decimal,sys
root=Path(__file__).resolve().parents[1]
def read(n):
 with (root/n).open(encoding="utf8",newline="") as f:return list(csv.DictReader(f))
def digest(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1048576),b""):h.update(b)
 return h.hexdigest()
m=json.loads((root/"manifest.json").read_text(encoding="utf8"))
for f in m["files"]:
 p=root/f["path"];assert p.is_file(),f["path"];assert p.stat().st_size==f["bytes"],f["path"];assert digest(p)==f["sha256"],f["path"]
actual={p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p.name!="manifest.json"}
assert actual=={x["path"] for x in m["files"]},"unexpected or missing payload file"
r=read("data/state_llc_postings.csv")
assert len(r)==38264
assert sum(int(x["cents"]) for x in r)==32138021437
assert sum(int(x["cents"]) for x in r if int(x["cents"])>0)==32264998515
assert sum(int(x["cents"]) for x in r if int(x["cents"])<0)==-126977078
a=read("data/repeated_posting_signatures.csv");assert len(a)==30 and sum(int(x["repeat_side_cents"]) for x in a)==16266304
h=read("data/state_housing_parish_recipients.csv");assert sum(int(x["net_cents"]) for x in h)==99203261101
a=read("data/state_housing_category_totals.csv");assert sum(int(x["net_cents"]) for x in a)==118065987313
assert len(read("data/sheriff_assurance_roster.csv"))==64
c=json.loads((root/"evidence/source_catalog.json").read_text(encoding="utf8"));ids={a["id"] for a in c}
for a in c:
 if a["file"]:assert digest(root/a["file"])==a["excerpt_sha256"],a["id"]
for a in json.loads((root/"evidence/claims.json").read_text(encoding="utf8")):
 assert set(a["source_ids"])<=ids,a["id"]
 assert all((root/f).is_file() for f in a["data_files"]),a["id"]
for a in json.loads((root/"evidence/data_catalog.json").read_text(encoding="utf8")):assert len(read(a["path"]))==a["rows"],a["path"]
print("PASS: all payload files, selected ledger totals, repeat-side sensitivity, housing totals, source links and data row counts.")

idx=json.loads((root/"research_index.json").read_text(encoding="utf8"))
assert all((root/p).is_file() for p in idx["entry_points"].values())
byid={x["id"]:x for x in c}
for a in json.loads((root/"evidence/source_aliases.json").read_text(encoding="utf8")):
 assert a["catalog_id"] in byid
 assert a["file"]==byid[a["catalog_id"]]["file"]
 if a["file"]: assert (root/a["file"]).is_file()
assert len(c)==idx["counts"]["public_references"]
assert len(list((root/"sources").glob("*.pdf")))==idx["counts"]["local_pdf_excerpts"]
print("PASS: entry points, source cross-reference and catalog counts.")

from decimal import Decimal
ppp=read("data/selected_ppp_loans.csv")
assert len(ppp)==11 and len({r["loan_id"] for r in ppp})==11
assert sum(Decimal(r["principal_usd"]) for r in ppp)==Decimal("1545773.59")
assert sum(Decimal(r["recorded_forgiveness_usd"]) for r in ppp if r["recorded_forgiveness_usd"])==Decimal("1216843.27")
assert len(read("data/broussard_reported_campaign_rows.csv"))==545
assert len(read("data/broussard_reported_payer_groups.csv"))==26
print("PASS: added PPP arithmetic and raw filing row counts.")
