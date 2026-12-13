#!/usr/bin/env python3
"""Build the current public evidence index using Python's standard library.

python Map/database/build.py --repo . --output Map/database/prison-records.sqlite
Use --source-index to regenerate the legacy map-source-links.csv export.
No web requests, downloads, private folders, or inferred entity matches are used.
"""

from __future__ import annotations

import argparse
from contextlib import closing
import csv
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import io
import json
import os
from pathlib import Path
import posixpath
import re
import sqlite3
import subprocess
import sys
import tempfile
from urllib.parse import urldefrag


SCHEMA_VERSION = "1.4"
INPUTS = (
    ('trump_activity', 'Map/financial-history/trump-disclosures/claims.csv', 'Trump reported trades and business changes', 'claims', True),
    ('trump_activity_captures', 'Map/financial-history/trump-disclosures/source-captures.csv', 'Trump activity source register', 'captures', True),
    ('presidential_decisions', 'Map/financial-history/presidential-decisions/claims.csv', 'Presidential decisions and recipients', 'claims', True),
    ('presidential_captures', 'Map/financial-history/presidential-decisions/source-captures.csv', 'Presidential decisions source register', 'captures', True),
    ('louisiana_oversight', 'Map/oversight/claims.csv', 'Louisiana oversight, payments and remedies', 'claims', True),
    ('money_trails', 'Map/money-trails/claims.csv', 'Money trails across war, detention and changes of government', 'claims', True),
    ('recurring_finance_claims', 'Map/political-events/recurring-finance/claims.csv', 'Recurring finance and public accountability claims', 'claims', True),
    ('policy_finance_claims', 'Map/political-events/policy-finance/claims.csv', 'Policy finance and public accountability claims', 'claims', True),
    ('health_emergency_claims', 'Map/political-events/health-emergencies/claims.csv', 'Health emergencies and preparedness claims', 'claims', True),
    ('enforcement_claims', 'Map/political-events/enforcement/claims.csv', 'Enforcement and financial accountability claims', 'claims', True),
    ('political_event_claims', 'Map/political-events/claims.csv', 'Political events and financial interests claims', 'claims', False),
    ('political_event_captures', 'Map/political-events/source-captures.csv', 'Political events and financial interests captures', 'captures', False),
    ('oil_claims', 'Map/financial-history/oil-comparison/claims.csv', 'Oil control and contractor payments claims', 'claims', False),
    ('oil_captures', 'Map/financial-history/oil-comparison/source-captures.csv', 'Oil control and contractor payments captures', 'captures', False),
    ('doj_claims', 'Map/doj-succession/claims.csv', 'DOJ succession and Antitrust staffing — December 9, 2026 claims', 'claims', False),
    ('doj_captures', 'Map/doj-succession/source-captures.csv', 'DOJ succession and Antitrust staffing — December 9, 2026 captures', 'captures', False),
    ('map_nodes', 'Map/cards.csv', 'Current map cards', 'nodes', True),
    ('map_relationships', 'Map/edges.csv', 'Current map relationships', 'relationships', True),
    ('financial_ledger', 'Map/ledger.csv', 'Financial ledger', 'financial', True),
    ('evidence_questions', 'Map/records/mechanisms/register.csv', 'Evidence questions', 'questions', True),
    ('election_claims', 'Map/presidential-elections/claims.csv', 'Presidential election receipts', 'claims', False),
    ('covid_claims', 'Map/covid-finances/claims.csv', 'COVID financial receipts', 'claims', False),
    ('election_captures', 'Map/presidential-elections/source-captures.csv', 'Presidential election source captures', 'captures', False),
    ('covid_captures', 'Map/covid-finances/source-captures.csv', 'COVID source captures', 'captures', False),
    ('history_claims', 'Map/financial-history/database-claims.csv', 'War, WTC and Iran financial receipts', 'claims', False),
    ('history_captures', 'Map/financial-history/database-source-captures.csv', 'War, WTC and Iran source captures', 'captures', False),
    ('issues', 'Map/database/issues/cards.csv', 'Reviewed issue cards and evidence links', 'issues', False),
)
SOURCE_INDEX_FIELDS = ("table", "id", "source_no", "title", "url", "locator", "local")

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE build_info (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE datasets (
 dataset_id TEXT PRIMARY KEY, title TEXT NOT NULL, repository_path TEXT NOT NULL UNIQUE,
 row_count INTEGER NOT NULL CHECK(row_count>=0), sha256 TEXT NOT NULL,
 git_blob_sha1 TEXT NOT NULL, byte_count INTEGER NOT NULL, columns_json TEXT NOT NULL
);
CREATE TABLE raw_rows (
 dataset_id TEXT NOT NULL REFERENCES datasets(dataset_id),
 row_number INTEGER NOT NULL CHECK(row_number>0), original_id TEXT NOT NULL,
 row_json TEXT NOT NULL, PRIMARY KEY(dataset_id,row_number)
);
CREATE TABLE items (
 item_id TEXT PRIMARY KEY, dataset_id TEXT NOT NULL, row_number INTEGER NOT NULL,
 original_id TEXT NOT NULL, item_kind TEXT NOT NULL, label TEXT NOT NULL,
 UNIQUE(dataset_id,row_number),
 FOREIGN KEY(dataset_id,row_number) REFERENCES raw_rows(dataset_id,row_number)
);
CREATE TABLE nodes (
 node_id TEXT PRIMARY KEY, item_id TEXT NOT NULL UNIQUE REFERENCES items(item_id),
 name TEXT NOT NULL, kind TEXT NOT NULL, caption TEXT NOT NULL, notes TEXT NOT NULL,
 x_text TEXT NOT NULL, y_text TEXT NOT NULL, sources_json TEXT NOT NULL
);
CREATE TABLE relationships (
 relationship_id TEXT PRIMARY KEY, item_id TEXT NOT NULL UNIQUE REFERENCES items(item_id),
 from_id TEXT NOT NULL REFERENCES nodes(node_id), to_id TEXT NOT NULL REFERENCES nodes(node_id),
 relationship_type TEXT NOT NULL, label TEXT NOT NULL, notes TEXT NOT NULL,
 start_text TEXT NOT NULL, end_text TEXT NOT NULL, sources_json TEXT NOT NULL
);
CREATE TABLE documents (
 document_id TEXT PRIMARY KEY, identity_basis TEXT NOT NULL,
 identity_value TEXT NOT NULL UNIQUE, url TEXT NOT NULL, repository_file TEXT NOT NULL
);
CREATE TABLE citations (
 citation_id TEXT PRIMARY KEY, item_id TEXT NOT NULL REFERENCES items(item_id),
 ordinal INTEGER NOT NULL CHECK(ordinal>0),
 document_id TEXT REFERENCES documents(document_id), title TEXT NOT NULL,
 exact_url TEXT NOT NULL, locator TEXT NOT NULL, included_copy TEXT NOT NULL,
 source_alias TEXT NOT NULL, capture_sha256 TEXT NOT NULL, source_role TEXT NOT NULL,
 UNIQUE(item_id,ordinal)
);
CREATE TABLE financial_entries (
 entry_id TEXT PRIMARY KEY, item_id TEXT NOT NULL UNIQUE REFERENCES items(item_id),
 state TEXT NOT NULL, period TEXT NOT NULL, basis TEXT NOT NULL,
 subject TEXT NOT NULL, detail TEXT NOT NULL, account TEXT NOT NULL,
 amount_text TEXT NOT NULL, amount_cents INTEGER, currency TEXT NOT NULL
);
CREATE TABLE claims (
 item_id TEXT PRIMARY KEY REFERENCES items(item_id), dataset_id TEXT NOT NULL REFERENCES datasets(dataset_id),
 original_id TEXT NOT NULL, person TEXT NOT NULL, entity TEXT NOT NULL,
 subject TEXT NOT NULL, claim_text TEXT NOT NULL, period TEXT NOT NULL,
 category TEXT NOT NULL, status TEXT NOT NULL, source_class TEXT NOT NULL,
 amount_text TEXT NOT NULL, amount_field TEXT NOT NULL, currency TEXT NOT NULL,
 unit TEXT NOT NULL, document_date TEXT NOT NULL, qualification TEXT NOT NULL,
 UNIQUE(dataset_id,original_id)
);
CREATE TABLE evidence_questions (
 question_id TEXT PRIMARY KEY, item_id TEXT NOT NULL UNIQUE REFERENCES items(item_id),
 title TEXT NOT NULL, chapter TEXT NOT NULL, evidence_status TEXT NOT NULL,
 acquisition_status TEXT NOT NULL, checked_scope TEXT NOT NULL,
 observed TEXT NOT NULL, missing TEXT NOT NULL, barrier TEXT NOT NULL,
 required_record TEXT NOT NULL, custodian TEXT NOT NULL,
 disclosure_duty TEXT NOT NULL, reopening_route TEXT NOT NULL,
 last_review TEXT NOT NULL, map_id TEXT NOT NULL
);
CREATE TABLE source_captures (
 capture_key TEXT PRIMARY KEY REFERENCES items(item_id), original_capture_id TEXT NOT NULL,
 source_alias TEXT NOT NULL, document_id TEXT REFERENCES documents(document_id),
 exact_url TEXT NOT NULL, title TEXT NOT NULL, retrieved_at TEXT NOT NULL,
 sha256 TEXT NOT NULL, byte_count_text TEXT NOT NULL, mime_type TEXT NOT NULL,
 access_status TEXT NOT NULL, capture_kind TEXT NOT NULL, archive_member TEXT NOT NULL,
 range_start TEXT NOT NULL, range_end TEXT NOT NULL,
 uncompressed_sha256 TEXT NOT NULL, uncompressed_bytes_text TEXT NOT NULL
);
CREATE TABLE issue_cards (
 issue_id TEXT PRIMARY KEY, item_id TEXT UNIQUE NOT NULL REFERENCES items(item_id),
 group_id TEXT NOT NULL, year INTEGER NOT NULL, area TEXT NOT NULL, basis TEXT NOT NULL,
 legal_status TEXT NOT NULL, coordination TEXT NOT NULL, title TEXT NOT NULL,
 finding TEXT NOT NULL, stake TEXT NOT NULL, qualification TEXT NOT NULL,
 next_record TEXT NOT NULL, disposition TEXT NOT NULL, reviewed_on TEXT NOT NULL,
 outcome TEXT NOT NULL, authority TEXT NOT NULL, effect TEXT NOT NULL
);
CREATE TABLE issue_topics (
 issue_id TEXT NOT NULL REFERENCES issue_cards(issue_id), topic TEXT NOT NULL,
 PRIMARY KEY(issue_id,topic)
);
CREATE TABLE issue_actors (
 issue_id TEXT NOT NULL REFERENCES issue_cards(issue_id), actor TEXT NOT NULL,
 PRIMARY KEY(issue_id,actor)
);
CREATE TABLE issue_links (
 issue_id TEXT NOT NULL REFERENCES issue_cards(issue_id),
 record_id TEXT NOT NULL REFERENCES items(item_id), position INTEGER NOT NULL,
 PRIMARY KEY(issue_id,record_id), UNIQUE(issue_id,position)
);
CREATE INDEX issue_topic ON issue_topics(topic);
CREATE INDEX issue_actor ON issue_actors(actor);
CREATE INDEX issue_record ON issue_links(record_id);
CREATE INDEX issue_group ON issue_cards(group_id);
CREATE VIEW issue_schedule AS
 SELECT r.original_id AS issue_id, j.key+1 AS position,
 json_extract(json_extract(r.row_json,'$.schedule'),'$.title') AS schedule_title,
 json_extract(j.value,'$[0]') AS entry,
 json_extract(json_extract(r.row_json,'$.schedule'),'$.cols[1]') AS measure,
 json_extract(j.value,'$[1]') AS value,
 json_extract(json_extract(r.row_json,'$.schedule'),'$.cols[2]') AS second_measure,
 CASE WHEN json_array_length(j.value)=4 THEN json_extract(j.value,'$[2]') END AS second_value,
 json_extract(j.value,'$[#-1]') AS source_url,
 json_extract(json_extract(r.row_json,'$.schedule'),'$.note') AS scope
 FROM raw_rows r, json_each(json_extract(r.row_json,'$.schedule'),'$.rows') j
 WHERE r.dataset_id='issues';
CREATE VIEW issue_index AS
 SELECT a.*,
 (SELECT group_concat(topic,' | ') FROM issue_topics t WHERE t.issue_id=a.issue_id) AS topics,
 (SELECT group_concat(actor,' | ') FROM issue_actors p WHERE p.issue_id=a.issue_id) AS actors,
 (SELECT count(*) FROM issue_links e WHERE a.issue_id=e.issue_id) AS record_count
 FROM issue_cards a;
CREATE VIEW issue_evidence AS
 SELECT h.issue_id,h.record_id,i.dataset_id,i.original_id,i.item_kind,h.position,
 c.citation_id,c.ordinal,c.exact_url,c.locator,c.source_role,c.source_alias,c.capture_sha256
 FROM (SELECT issue_id,record_id,position FROM issue_links UNION ALL
       SELECT issue_id,item_id,0 FROM issue_cards) h
 JOIN items i ON i.item_id=h.record_id JOIN citations c ON c.item_id=h.record_id;
CREATE VIEW records_without_issue AS
 SELECT i.item_id,i.item_kind,i.label,i.dataset_id FROM items i
 WHERE i.item_kind IN ('claims','questions','financial')
 AND NOT EXISTS (SELECT 1 FROM issue_links l WHERE l.record_id=i.item_id);
CREATE INDEX relationship_from ON relationships(from_id);
CREATE INDEX relationship_to ON relationships(to_id);
CREATE INDEX relationship_kind ON relationships(relationship_type);
CREATE INDEX citation_item ON citations(item_id);
CREATE INDEX citation_document ON citations(document_id);
CREATE INDEX capture_document ON source_captures(document_id);
CREATE INDEX financial_subject ON financial_entries(subject);
CREATE INDEX claim_entity ON claims(entity);
CREATE VIEW dataset_counts AS
 SELECT dataset_id,title,repository_path,row_count,sha256 FROM datasets;
CREATE VIEW cited_relationships AS
 SELECT r.relationship_id,n1.name AS from_name,r.relationship_type,r.label,
 n2.name AS to_name,r.notes,c.ordinal,c.title AS source_title,
 c.exact_url,c.locator,c.included_copy
 FROM relationships r JOIN nodes n1 ON n1.node_id=r.from_id
 JOIN nodes n2 ON n2.node_id=r.to_id LEFT JOIN citations c ON c.item_id=r.item_id;
CREATE VIEW claims_with_receipts AS
 SELECT q.dataset_id,q.original_id,q.person,q.entity,q.subject,q.claim_text,
 q.period,q.category,q.status,q.amount_text,q.amount_field,q.currency,q.unit,
 q.qualification,c.ordinal,c.title AS source_title,c.exact_url,c.locator,
 c.source_alias,c.capture_sha256,c.source_role
 FROM claims q LEFT JOIN citations c ON c.item_id=q.item_id;
CREATE VIEW payments_by_basis AS
 SELECT state,period,basis,currency,COUNT(*) AS record_count
 FROM financial_entries GROUP BY state,period,basis,currency;
CREATE VIEW questions_by_custodian AS
 SELECT question_id,title,custodian,required_record,observed,missing,
 evidence_status,acquisition_status,reopening_route,last_review
 FROM evidence_questions;
CREATE VIEW source_index AS
 SELECT i.dataset_id,i.original_id,c.ordinal,c.title,c.exact_url,c.locator,
 c.included_copy,c.document_id FROM citations c JOIN items i USING(item_id);
"""


def dumps(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def first(row, *keys):
    return next((row.get(k, "") for k in keys if row.get(k, "")), "")


def git_value(repo, *args):
    try:
        p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                           text=True, check=False, timeout=15)
        return p.stdout.strip() if p.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def git_sha(value, option):
    if value is None:
        return None
    require(re.fullmatch(r"(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})", value) is not None,
            f"{option} must be a complete 40- or 64-character hexadecimal Git SHA")
    return value.lower()


def load_inputs(repo, require_all=False):
    loaded = []
    missing_optional = []
    for dataset_id, relative, title, kind, required in INPUTS:
        file = repo / relative
        require(not file.is_symlink(), f"Input must not be a symlink: {relative}")
        if not file.is_file():
            require(not (required or require_all), f"Required input missing: {relative}")
            missing_optional.append(relative)
            continue
        require(file.resolve().is_relative_to(repo), f"Input escapes repository: {relative}")
        payload = file.read_bytes()
        reader = csv.DictReader(io.StringIO(payload.decode("utf-8-sig"), newline=""))
        columns = reader.fieldnames or []
        require(columns and len(columns) == len(set(columns)), f"Invalid columns: {relative}")
        rows = list(reader)
        for number, row in enumerate(rows, 1):
            require(None not in row and all(value is not None for value in row.values()),
                    f"CSV field count mismatch: {relative} row {number}")
        sha = hashlib.sha256(payload).hexdigest()
        blob = hashlib.sha1(f"blob {len(payload)}\0".encode() + payload).hexdigest()
        loaded.append({"id": dataset_id, "path": relative, "title": title, "kind": kind,
                       "rows": rows, "columns": columns, "sha256": sha,
                       "git_blob_sha1": blob, "bytes": len(payload)})
    return loaded, missing_optional


def source_list(raw, context):
    if not raw:
        return []
    value = json.loads(raw)
    require(isinstance(value, list) and all(isinstance(x, dict) for x in value),
            f"Sources are not an object list: {context}")
    return value


def string_list(raw, context):
    if not raw:
        return []
    value = json.loads(raw)
    require(isinstance(value, list) and all(isinstance(x, str) for x in value),
            f"Expected JSON string list: {context}")
    return value


def document(db, url="", included_copy=""):
    if url:
        canonical = urldefrag(url)[0]
        identity, basis, local = "url:" + canonical, "url_without_fragment", ""
    elif included_copy:
        local = posixpath.normpath(posixpath.join("Map", included_copy.replace("\\", "/")))
        identity, basis, canonical = "repository:" + local, "repository_path", ""
    else:
        return None
    doc_id = "doc:" + hashlib.sha256(identity.encode("utf-8")).hexdigest()
    db.execute("INSERT OR IGNORE INTO documents VALUES (?,?,?,?,?)",
               (doc_id, basis, identity, canonical, local))
    return doc_id


def citation(db, item_id, number, source, *, role="source", alias="", capture_hash=""):
    values = {key: source.get(key, "") or "" for key in ("title", "url", "locator", "local")}
    require(all(isinstance(x, str) for x in values.values()), f"Non-text citation: {item_id}")
    doc_id = document(db, values["url"], values["local"])
    db.execute("INSERT INTO citations VALUES (?,?,?,?,?,?,?,?,?,?,?)",
               (f"{item_id}:citation:{number}", item_id, number, doc_id,
                values["title"], values["url"], values["locator"], values["local"],
                alias, capture_hash, role))


def cents(text, context):
    if text == "":
        return None
    try:
        value = Decimal(text) * 100
    except InvalidOperation as error:
        raise ValueError(f"Invalid ledger amount: {context}: {text}") from error
    require(value.is_finite() and value == value.to_integral_value(),
            f"Ledger amount is not an exact cent value: {context}: {text}")
    result = int(value)
    require(-(2**63) <= result < 2**63, f"Amount outside SQLite integer range: {context}")
    return result


def claim_unit(row, amount_field):
    """Preserve a supplied unit; infer currency only from an explicit source field."""
    explicit = first(row, "unit", "amount_unit")
    if explicit:
        return explicit
    if not amount_field or row.get(amount_field, "") == "":
        return ""
    if amount_field == "financial_amount_usd":
        return "USD"
    return row.get("currency", "") or ""


def add_claim_citations(db, item_id, row):
    urls = string_list(row.get("source_urls", ""), item_id + " source_urls")
    aliases = string_list(row.get("source_ids", ""), item_id + " source_ids")
    primary = row.get("source_url", "") or (urls[0] if urls else "")
    ordered = []
    for url in ([primary] if primary else []) + urls:
        if url and url not in ordered:
            ordered.append(url)
    for number, url in enumerate(ordered, 1):
        is_primary = url == primary
        alias = row.get("source_id", "") if is_primary else ""
        if not alias and url in urls:
            position = urls.index(url)
            alias = aliases[position] if position < len(aliases) else ""
        citation(db, item_id, number,
                 {"title": row.get("source_title", ""), "url": url,
                  "locator": row.get("locator", "") if is_primary else ""},
                 role="primary" if is_primary else "additional",
                 alias=alias, capture_hash=row.get("capture_sha256", "") if is_primary else "")


def import_issue(db, item_id, row):
    """Issue topics are editorial classifications. Legal posture is a separate, required field."""
    key = row["id"]
    check = lambda v, msg: require(v, f"Issue {key}: {msg}")
    for field in ("id", "group_id", "year", "area", "basis", "legal_status", "coordination",
                  "title", "finding", "stake", "qualification", "next_record", "reviewed_on"):
        check(bool(row[field].strip()), "missing "+field)
    for field in ("id", "group_id"):
        check(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", row[field]), "invalid "+field)
    check(1800 <= int(row["year"]) <= 2100, "index year")
    datetime.strptime(row["reviewed_on"], "%Y-%m-%d")
    tags = string_list(row["topics"], key)
    actors = string_list(row["actors"], key)
    links = string_list(row["record_ids"], key)
    extra = json.loads(row["extra_sources"])
    check(isinstance(extra,list) and (links or extra), "needs at least one supporting record")
    for name, seq in (("topics",tags), ("actors",actors), ("references",links)):
        check(len(seq) == len(set(seq)) and all(z.strip() for z in seq), "duplicate or blank "+name)
    check(bool(actors and tags) and set(tags) <= {"crime","conflict","benefit","coordination","money",
          "reporting","oversight","harm","power"}, "invalid classification")
    check(row["basis"] in {"Record","Court record","Agency finding","Audit","Comparison","Counterevidence","Allegation",
          "Disputed account","Admission","Calculation"}, "basis")
    crim = {"Criminal charge","Guilty plea","Conviction","Mixed verdict","Plea and clemency",
            "Non-prosecution","Deferred prosecution","Acquittal","Criminal dismissal","Conviction vacated"}
    other = {"None","Prosecution declined","Civil complaint","Civil settlement","Civil ruling","Judgment vacated","Administrative action",
             "Audit finding","Civil dismissal"}
    status = row["legal_status"]
    check(status in crim|other and (("crime" in tags)==(status in crim)), "criminal scope needs a matching procedural status")
    coord = row["coordination"]
    check(coord in {"None","Reported role","Reported outreach","Documented contact","Documented cooperation",
          "Shared interest","Shared control","Alleged coordination","Conspiracy charge","Conspiracy plea",
          "Conspiracy verdict","Civil verdict vacated"}, "coordination")
    check(("coordination" in tags)==(coord!="None"), "set both the coordination topic and the kind of link")
    needed = {"Conspiracy charge":{"Criminal charge"}, "Conspiracy plea":{"Guilty plea","Plea and clemency"},
              "Conspiracy verdict":{"Mixed verdict","Conviction"}, "Civil verdict vacated":{"Judgment vacated"}}
    check(coord not in needed or status in needed[coord], "inconsistent conspiracy status")
    check(len(row["finding"])<=360 and len(row["title"])<=110, "split into shorter records")
    result = row["outcome"]
    valid = ['Accounting unresolved', 'Civil settlement', 'Clemency with obligations', 'Complaint filed', 'Conditional approval', 'Contract action', 'Contract decision', 'Contract terms', 'Correction reported', 'Disclosure amended', 'Disclosure only', 'Fee paid', 'Fee relief', 'Final outcome unverified', 'Financial sanction', 'Financial sanction paid', 'Institutional remedy', 'Institutional transfer', 'Judgment vacated', 'Limited waiver', 'Mixed outcomes', 'No added civil fine', 'No discipline', 'No recommendations', 'Not assessed', 'Oversight requested', 'Ownership documented', 'Prison sentence', 'Prosecution declined', 'Recommendation closed', 'Recommendations open', 'Reconciled', 'Recusal documented', 'Regulatory authorization', 'Review initiated', 'Review referred', 'Rule adopted', 'Sentence unverified', 'Spending authorized', 'State takeover', 'Transaction documented', 'Unconditional discharge', 'Withholding upheld']
    valid.extend(["Civil judgment paid","Repeat finding","Debt repaid","Claim denied","Jurisdictional dismissal","Cost reduction","Recovery sought"])
    check(row.get("follow_up","0") in {"0","1"}, "follow-up marker")
    sch=json.loads(row.get("schedule","{}"))
    if sch:
        check(bool(sch.get("title") and sch.get("note") and sch.get("rows")),"incomplete evidence table")
        check(len(sch["cols"]) in (2,3),"two or three columns")
        urls={e["url"] for e in extra}
        for step in sch["rows"]:
            check(len(step)==len(sch["cols"])+1 and step[-1] in urls and all(isinstance(v,str) and v for v in step),"uncited schedule row")
    check(result in valid, "unknown outcome")
    check(all(bool(row[k].strip())==(result!="Not assessed") for k in ("authority","effect")), "supply source or decision maker and consequence together")
    rules = {"Unconditional discharge":{"Conviction"},"Prosecution declined":{"Prosecution declined"},
        "No discipline":{"Administrative action"},"No added civil fine":{"Administrative action"},
        "Fee relief":{"Administrative action"},"Prison sentence":{"Conviction","Guilty plea","Mixed verdict"},
        "Judgment vacated":{"Judgment vacated"},"Civil settlement":{"Civil settlement"},
        "Clemency with obligations":{"Plea and clemency"}}
    rules.update({"Financial sanction paid":{"Guilty plea","Conviction","Mixed verdict"},
                  "Institutional remedy":{"Civil ruling"},"Withholding upheld":{"Civil ruling"},
                  "Complaint filed":{"Civil complaint"},"No recommendations":{"Audit finding"},
                  "Recommendations open":{"Audit finding"},"Recommendation closed":{"Audit finding"},
                  "Correction reported":{"Audit finding"}})
    rules.update({"Civil judgment paid":{"Civil ruling"},"Repeat finding":{"Audit finding"},"Claim denied":{"Civil ruling"},"Recovery sought":{"Civil ruling"},"Jurisdictional dismissal":{"Civil dismissal"}})
    check(result not in rules or status in rules[result], "incompatible outcome and status")
    if result in {"Prosecution declined","Unconditional discharge","No discipline"}:
        check(row["basis"] in {"Court record","Agency finding"}, "outcome requires an express finding")
    db.execute("INSERT INTO issue_cards VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
      (key,item_id,row["group_id"],int(row["year"]),row["area"],row["basis"],status,coord,row["title"],
       row["finding"],row["stake"],row["qualification"],row["next_record"],row["disposition"],row["reviewed_on"],result,row["authority"],row["effect"]))
    db.executemany("INSERT INTO issue_actors VALUES(?,?)", [(key,x) for x in actors])
    db.executemany("INSERT INTO issue_topics VALUES(?,?)", [(key,x) for x in tags])
    for pos, target in enumerate(links,1):
        ok = db.execute("""SELECT 1 FROM items i WHERE i.item_id=?
          AND i.item_kind IN ('claims','questions','financial','relationships','nodes')
          AND EXISTS (SELECT 1 FROM citations c WHERE c.item_id=i.item_id AND c.exact_url LIKE 'https://%')""",
          (target,)).fetchone()
        check(ok, "unknown or uncited reference "+target)
        db.execute("INSERT INTO issue_links VALUES(?,?,?)", (key,target,pos))
    seen = set()
    for n, info in enumerate(extra,1):
        check(isinstance(info,dict) and info.get("title","").strip()
              and re.fullmatch(r"https://[^\s]+",info.get("url","")), "invalid extra source")
        check(info["url"] not in seen, "duplicate extra source")
        seen.add(info["url"])
        citation(db,item_id,n,info,role="supplement")


def import_data(db, loaded):
    source_index = []
    for dataset in loaded:
        dataset_id, kind = dataset["id"], dataset["kind"]
        db.execute("INSERT INTO datasets VALUES (?,?,?,?,?,?,?,?)",
                   (dataset_id, dataset["title"], dataset["path"], len(dataset["rows"]),
                    dataset["sha256"], dataset["git_blob_sha1"], dataset["bytes"], dumps(dataset["columns"])))
        seen_ids = set()
        for row_no, row in enumerate(dataset["rows"], 1):
            original_id = first(row, "id", "capture_id", "source_id")
            if kind != "captures":
                require(original_id and original_id not in seen_ids,
                        f"Blank or repeated ID in {dataset['path']}: {original_id!r}")
                seen_ids.add(original_id)
                item_id = dataset_id + ":" + original_id
            else:
                item_id = f"{dataset_id}:row:{row_no}"
            db.execute("INSERT INTO raw_rows VALUES (?,?,?,?)",
                       (dataset_id, row_no, original_id, dumps(row)))
            label = first(row, "name", "title", "claim", "source_title", "entity", "subject")
            db.execute("INSERT INTO items VALUES (?,?,?,?,?,?)",
                       (item_id, dataset_id, row_no, original_id, kind, label))
            if kind in ("nodes", "relationships"):
                sources = source_list(row.get("sources", ""), item_id)
                if kind == "nodes":
                    db.execute("INSERT INTO nodes VALUES (?,?,?,?,?,?,?,?,?)",
                               (original_id, item_id, row["name"], row["kind"], row["caption"],
                                row["notes"], row["x"], row["y"], row.get("sources", "")))
                    index_table = "cards"
                else:
                    require(row.get("relation_type"), f"Relationship type missing: {original_id}")
                    db.execute("INSERT INTO relationships VALUES (?,?,?,?,?,?,?,?,?,?)",
                               (original_id, item_id, row["from"], row["to"], row["relation_type"],
                                row["label"], row["notes"], row["start"], row["end"], row.get("sources", "")))
                    index_table = "edges"
                for number, source in enumerate(sources, 1):
                    citation(db, item_id, number, source)
                    source_index.append({"table": index_table, "id": original_id, "source_no": number,
                                         **{key: source.get(key, "") or "" for key in ("title", "url", "locator", "local")}})
            elif kind == "financial":
                db.execute("INSERT INTO financial_entries VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                           (original_id, item_id, row["state"], row["period"], row["basis"], row["name"],
                            row["detail"], row["account"], row["usd"], cents(row["usd"], original_id), "USD"))
                source = {"title": "Financial posting", "url": row["url"], "locator": row["locator"], "local": ""}
                citation(db, item_id, 1, source)
                source_index.append({"table": "ledger", "id": original_id, "source_no": 1, **source})
            elif kind == "claims":
                amount_field = next((k for k in ("financial_amount_usd", "amount") if row.get(k)), "")
                db.execute("INSERT INTO claims VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (item_id, dataset_id, original_id, row.get("person", ""), row.get("entity", ""),
                            row.get("subject", ""), row["claim"], row.get("period", ""),
                            first(row, "financial_category", "category"), row.get("status", ""),
                            row.get("source_class", ""), row.get(amount_field, ""), amount_field,
                            row.get("currency", ""), claim_unit(row, amount_field), row.get("document_date", ""),
                            first(row, "limits", "qualification")))
                add_claim_citations(db, item_id, row)
            elif kind == "issues":
                import_issue(db, item_id, row)
            elif kind == "questions":
                db.execute("INSERT INTO evidence_questions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (original_id, item_id, row["title"], row["chapter"], row["evidence_status"],
                            row["acquisition_status"], row["checked_scope"], row["observed"], row["missing"],
                            row["barrier"], row["required"], row["custodian"], row["disclosure_duty"],
                            row["route"], row["last_review"], row["map_id"]))
                urls = [value.strip() for value in row.get("sources", "").split("|") if value.strip()]
                for number, url in enumerate(urls, 1):
                    citation(db, item_id, number, {"title": row["title"], "url": url})
            elif kind == "captures":
                url = first(row, "url", "final_url")
                db.execute("INSERT INTO source_captures VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (item_id, row.get("capture_id", ""), first(row, "source_id", "id"),
                            document(db, url), url, first(row, "title", "source_title"),
                            first(row, "retrieved_at", "retrieved", "retrieved_at_utc"), row.get("sha256", ""),
                            row.get("bytes", ""), row.get("mime_type", ""),
                            first(row, "access_status", "status", "status_code", "http_status"),
                            row.get("capture_kind", ""), row.get("archive_member", ""),
                            row.get("range_start", ""), row.get("range_end", ""),
                            row.get("uncompressed_sha256", ""), row.get("uncompressed_bytes", "")))
    return source_index


def verify(db, loaded, index_rows):
    integrity = [row[0] for row in db.execute("PRAGMA integrity_check")]
    require(integrity == ["ok"], f"SQLite integrity check failed: {integrity}")
    foreign_keys = list(db.execute("PRAGMA foreign_key_check"))
    require(not foreign_keys, f"Foreign key failures: {foreign_keys[:5]}")
    for dataset in loaded:
        count = db.execute("SELECT COUNT(*) FROM raw_rows WHERE dataset_id=?", (dataset["id"],)).fetchone()[0]
        require(count == len(dataset["rows"]), f"Row count mismatch: {dataset['path']}")
        actual = db.execute("SELECT row_json FROM raw_rows WHERE dataset_id=? ORDER BY row_number",
                            (dataset["id"],)).fetchall()
        require([json.loads(row[0]) for row in actual] == dataset["rows"],
                f"Original row roundtrip failed: {dataset['path']}")
    tables = ("datasets", "raw_rows", "items", "nodes", "relationships", "documents", "citations",
              "financial_entries", "claims", "evidence_questions", "source_captures",
              "issue_cards", "issue_topics", "issue_actors", "issue_links")
    counts = {table: db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in tables}
    expected = {"nodes": "nodes", "relationships": "relationships", "financial_entries": "financial",
                "claims": "claims", "evidence_questions": "questions", "source_captures": "captures",
                "issue_cards": "issues"}
    for table, kind in expected.items():
        require(counts[table] == sum(len(d["rows"]) for d in loaded if d["kind"] == kind),
                f"Typed row count mismatch: {table}")
    require(counts["issue_cards"] == db.execute("SELECT count(DISTINCT issue_id) FROM issue_evidence").fetchone()[0],
            "Issue without evidence")
    counts["relationship_types"] = db.execute("SELECT COUNT(DISTINCT relationship_type) FROM relationships").fetchone()[0]
    counts["relationships_with_citations"] = db.execute("SELECT COUNT(*) FROM relationships r WHERE EXISTS (SELECT 1 FROM citations c WHERE c.item_id=r.item_id)").fetchone()[0]
    for key in ("map_nodes", "map_relationships", "financial_ledger"):
        counts[key + "_citations"] = db.execute("SELECT COUNT(*) FROM citations c JOIN items i USING(item_id) WHERE i.dataset_id=?", (key,)).fetchone()[0]
    counts["source_index_rows"] = len(index_rows)
    require(len(index_rows) == sum(counts[key + "_citations"] for key in ("map_nodes", "map_relationships", "financial_ledger")), "Source index count mismatch")
    require(counts["raw_rows"] == counts["items"], "Missing imported items")
    return counts


def atomic_bytes(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(payload)
            file.flush()
            os.fsync(file.fileno())
        require(Path(name).read_bytes() == payload, f"Write readback failed: {path}")
        os.replace(name, path)
    finally:
        if Path(name).exists():
            Path(name).unlink()


def build(repo, output, manifest_path, source_index_path=None, *, source_commit=None,
          source_tree=None, require_all=False):
    repo, output = repo.resolve(), output.resolve()
    source_commit = git_sha(source_commit, "--source-commit")
    source_tree = git_sha(source_tree, "--source-tree")
    require(repo.is_dir(), f"Repository directory missing: {repo}")
    loaded, missing_optional = load_inputs(repo, require_all=require_all)
    input_paths = {(repo / dataset["path"]).resolve() for dataset in loaded}
    outputs = [output, manifest_path.resolve()] + ([source_index_path.resolve()] if source_index_path else [])
    require(len(set(outputs)) == len(outputs) and not (set(outputs) & input_paths), "Output paths overlap inputs or each other")
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix="." + output.name + ".", suffix=".tmp", dir=output.parent)
    os.close(fd)
    db = None
    try:
        db = sqlite3.connect(temporary)
        # This database is a disposable sibling of the published file until validation succeeds.
        db.execute("PRAGMA journal_mode=MEMORY")
        db.execute("PRAGMA cache_size=-131072")
        db.execute("PRAGMA temp_store=MEMORY")
        db.executescript(SCHEMA)
        metadata = {"schema_version": SCHEMA_VERSION,
                    "built_at_utc": datetime.now(timezone.utc).isoformat(),
                    "git_commit": source_commit if source_commit is not None else git_value(repo, "rev-parse", "HEAD"),
                    "git_tree": source_tree if source_tree is not None else git_value(repo, "rev-parse", "HEAD^{tree}"),
                    "git_identity_source": "supplied_snapshot_identity" if source_commit is not None or source_tree is not None else "checkout_detection",
                    "input_requirement": "all_listed_inputs" if require_all else "required_inputs_only",
                    "scope": "Current map, ledger, question register and listed election/COVID and supplemental war/WTC/Iran receipt registers and cross-case money trails, including reviewed issue cards and stable links",
                    "identity_rule": "Original dataset IDs retained; no name-based entity merging",
                    "money_rule": "Original ledger basis retained; no combined spending or profit total"}
        for key, value in metadata.items():
            db.execute("INSERT INTO build_info VALUES (?,?)", (key, value))
        index_rows = import_data(db, loaded)
        counts = verify(db, loaded, index_rows)
        db.commit()
        db.execute("VACUUM")
        db.close()
        db = None
        # Reopen the written database through an independent connection.
        # sqlite3.Connection's own context manager ends a transaction but does
        # not close the connection. Close this verifier before replacing the
        # file so Windows releases its handle on success and on exceptions.
        with closing(sqlite3.connect(temporary)) as check:
            check.execute("PRAGMA foreign_keys=ON")
            require(verify(check, loaded, index_rows) == counts, "Reopened database differs")
        for dataset in loaded:
            actual = hashlib.sha256((repo / dataset["path"]).read_bytes()).hexdigest()
            require(actual == dataset["sha256"], f"Input changed during build: {dataset['path']}")
        payload = Path(temporary).read_bytes()
        manifest = {**metadata, "database_filename": output.name,
                    "database_sha256": hashlib.sha256(payload).hexdigest(),
                    "database_bytes": len(payload), "counts": counts,
                    "inputs": [{key: value for key, value in dataset.items() if key not in ("rows", "kind")}
                               | {"row_count": len(dataset["rows"])} for dataset in loaded],
                    "optional_inputs_absent": missing_optional,
                    "verification": {"integrity_check": "ok", "foreign_key_check": "ok",
                                     "original_row_roundtrip": "ok", "reopened_database": "ok",
                                     "inputs_unchanged_during_build": "ok"}}
        if source_index_path:
            stream = io.StringIO(newline="")
            writer = csv.DictWriter(stream, fieldnames=SOURCE_INDEX_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(index_rows)
            index_payload = stream.getvalue().encode("utf-8-sig")
            rows_back = list(csv.DictReader(io.StringIO(index_payload.decode("utf-8-sig"), newline="")))
            expected_rows = [{key: str(row[key]) for key in SOURCE_INDEX_FIELDS} for row in index_rows]
            require(rows_back == expected_rows, "Regenerated source-index row roundtrip failed")
            manifest["source_index"] = {"filename": source_index_path.name, "row_count": len(rows_back),
                                        "sha256": hashlib.sha256(index_payload).hexdigest()}
            atomic_bytes(source_index_path.resolve(), index_payload)
        os.replace(temporary, output)
        atomic_bytes(manifest_path.resolve(), (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        return manifest
    finally:
        if db is not None:
            db.close()
        if Path(temporary).exists():
            Path(temporary).unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True, help="Root of the public repository checkout")
    parser.add_argument("--output", type=Path, required=True, help="Output prison-records.sqlite path")
    parser.add_argument("--manifest", type=Path, help="Build manifest; default: build-manifest.json beside database")
    parser.add_argument("--source-index", type=Path, help="Explicit output path for regenerated map-source-links.csv")
    parser.add_argument("--source-commit", help="Complete Git commit SHA for an isolated public snapshot; default: detect checkout HEAD")
    parser.add_argument("--source-tree", help="Complete Git tree SHA for an isolated public snapshot; default: detect checkout HEAD tree")
    parser.add_argument("--require-all", action="store_true", help="Require every listed input and receipt register for publication")
    args = parser.parse_args()
    manifest_path = args.manifest or args.output.parent / "build-manifest.json"
    try:
        manifest = build(args.repo, args.output, manifest_path, args.source_index,
                         source_commit=args.source_commit, source_tree=args.source_tree,
                         require_all=args.require_all)
    except (OSError, ValueError, sqlite3.Error, KeyError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"status": "ok", "database": str(args.output), "manifest": str(manifest_path),
                      "sha256": manifest["database_sha256"], "counts": manifest["counts"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
