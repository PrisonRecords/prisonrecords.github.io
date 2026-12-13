-- Run queries separately in any SQLite client.

-- 1. Which current source tables were included, and how many rows?
SELECT title, repository_path, row_count, sha256
FROM dataset_counts
ORDER BY repository_path;

-- 2. Read one facility's relationships beside their source pages.
-- Change Catahoula to another facility, company or public body.
SELECT from_name, relationship_type, label, to_name,
       source_title, exact_url, locator
FROM cited_relationships
WHERE from_name LIKE '%Catahoula%' OR to_name LIKE '%Catahoula%'
ORDER BY relationship_type, relationship_id, ordinal;

-- 3. Find ledger entries and retain their original accounting basis.
SELECT f.entry_id, f.state, f.period, f.basis, f.subject,
       f.amount_text, f.currency, f.account, c.exact_url, c.locator
FROM financial_entries AS f
LEFT JOIN citations AS c ON c.item_id = f.item_id
WHERE f.subject LIKE '%LaSalle%'
ORDER BY f.period, f.entry_id, c.ordinal;

-- 4. Read a financial-interest claim together with its receipt.
SELECT dataset_id, original_id, person, entity, claim_text,
       period, amount_text, amount_field, source_title, exact_url, locator
FROM claims_with_receipts
WHERE person LIKE '%Fauci%' OR entity LIKE '%Halliburton%'
ORDER BY dataset_id, original_id, ordinal;

-- 5. Identify the record needed to continue a named money trail.
SELECT question_id, title, observed, required_record,
       custodian, reopening_route, last_review
FROM questions_by_custodian
WHERE title LIKE '%Catahoula%'
ORDER BY question_id;

-- 6. Locate a captured source file's recorded hash.
SELECT s.original_capture_id, s.source_alias, s.title, s.exact_url,
       s.retrieved_at, s.sha256, s.byte_count_text, s.archive_member
FROM source_captures AS s
WHERE s.title LIKE '%disclosure%'
ORDER BY s.retrieved_at, s.capture_key;

-- 7. Inspect the exact original CSV row for a selected item.
SELECT i.item_id, d.repository_path, r.row_number, r.row_json
FROM items AS i
JOIN raw_rows AS r ON r.dataset_id=i.dataset_id AND r.row_number=i.row_number
JOIN datasets AS d ON d.dataset_id=i.dataset_id
WHERE i.original_id='FAUCI-001';

-- 8. Count records within their existing bases and periods.
SELECT state, period, basis, currency, record_count
FROM payments_by_basis
ORDER BY state, period, basis;

-- Issue filters describe the matter. Read the finding and posture before naming a person.
SELECT a.issue_id, a.title, a.legal_status, a.coordination, a.finding, a.qualification
FROM issue_cards a JOIN issue_topics t USING(issue_id)
WHERE t.topic='crime' ORDER BY a.year DESC, a.title;

-- A joint search by actor and topic. Use the original spelling from issue_actors.
SELECT DISTINCT c.issue_id, c.title, c.stake, c.next_record
FROM issue_cards c JOIN issue_actors a USING(issue_id) JOIN issue_topics t USING(issue_id)
WHERE a.actor='G42' AND t.topic='conflict';

-- The cited record, page link and original source locator behind each conclusion.
SELECT record_id, exact_url, locator, source_alias, capture_sha256
FROM issue_evidence WHERE issue_id='union-welfare' ORDER BY position, ordinal;

-- Search the open work without treating unreviewed evidence as a negative finding.
SELECT dataset_id, count(*) AS rows_without_card
FROM records_without_issue GROUP BY dataset_id ORDER BY rows_without_card DESC;

-- Affirmative decisions at a particular stage. Read other consequences in effect.
SELECT issue_id,title,legal_status,outcome,authority,effect,qualification FROM issue_index
WHERE outcome IN ('Unconditional discharge','No discipline','Prosecution declined') ORDER BY outcome,year;

-- An agency response can change an institution without demonstrating personal punishment or collection.
SELECT title, outcome, authority, effect, next_record FROM issue_index
WHERE outcome IN ('Recommendation closed','Correction reported','Recommendations open','Contract action','No recommendations','Institutional remedy','State takeover')
ORDER BY outcome, year;

-- Preserve the period, source and accounting unit. Stages can overlap.
SELECT * FROM issue_schedule ORDER BY issue_id,position;
