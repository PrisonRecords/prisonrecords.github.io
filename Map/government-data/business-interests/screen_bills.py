"""Screen 119th Congress GovInfo bill titles and summaries against disclosed companies.

Usage: python screen_bills.py ARCHIVE_DIRECTORY
Place the GovInfo hr.zip and s.zip archives in ARCHIVE_DIRECTORY. The script
reads the published observations and identity crosswalk and writes
legislative-screen.json alongside this file. Requires Python 3 and lxml.
"""

import argparse
import csv
import hashlib
import html
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple
from zipfile import ZipFile

from lxml import etree


DATA_DIRECTORY = Path(__file__).resolve().parent
AS_OF = "2026-12-06"
EXACT_NAME = "Exact displayed company name"

# Each pair matches a company name first and bill text second.
SECTOR_PATTERNS = {
    'Automobile dealerships': (
        r'\b(auto dealers?|automotive dealers?|motorcars|auto sales|dealership|nissan of|ford of|honda of|chevrolet of)\b',
        r'\b(automobile dealers?|auto dealers?|motor vehicle dealers?|automobile dealerships?|motor vehicle dealerships?)\b',
    ),
    'Drug compounding': (
        r'\bcompound(?:ing|ed)\b',
        r'\b(compound(?:ed|ing) (?:prescription )?(?:drug|pharmac)|drug compound(?:ing|er)|pharmacy compound(?:ing|er))',
    ),
    'Pharmacies': (
        r'\b(pharmacy|pharmacies|pharmacists?)\b',
        r'\b(pharmacists?|pharmacies|pharmacy benefit managers?)\b',
    ),
    'Oil and gas': (
        r'\b(oil (?:and |& )?gas|oilfield|drilling|oil and exploration)\b',
        r'\b(oil and gas leas(?:e|ing)|oil and gas drill(?:ing|ers)|oil and gas producers?|oilfield services?)\b',
    ),
    'Real estate brokerage': (
        r'\b(real estate brokerage|realtors?|realty)\b',
        r'\b(real estate brokers?|real estate brokerage|real estate commissions?)\b',
    ),
    'Commercial fishing': (
        r'\b(fisheries|commercial fishing)\b',
        r'\b(commercial fishing|commercial fisheries|commercial fishermen)\b',
    ),
    'Homebuilding': (
        r'\b(homebuilders?|home builders?)\b',
        r'\b(homebuilders?|home builders?|homebuilding)\b',
    ),
    'Trucking': (
        r'\b(trucking|freight haulers?)\b',
        r'\b(trucking companies|motor carriers?|commercial truck drivers?)\b',
    ),
    'Insurance agencies': (
        r'\b(insurance agency|insurance brokerage)\b',
        r'\b(insurance agents?|insurance brokers?|insurance agencies)\b',
    ),
    'Agricultural operations': (
        r'\b(farms?|ranch(?:es)?|cattle)\b',
        r'\b(farmers?|ranchers?|agricultural producers?|livestock producers?)\b',
    ),
}
SECTOR_RULES = {
    sector: (re.compile(company, re.I), re.compile(bill, re.I))
    for sector, (company, bill) in SECTOR_PATTERNS.items()
}


class Observation(NamedTuple):
    entity: str
    holder: str
    filing: str
    relation: str


class Sponsorship(NamedTuple):
    seat: str
    chamber: str
    party: str
    sectors: set


def normalize_words(text):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower()).split())


def read_seats():
    path = DATA_DIRECTORY.parent / "federal-identity-crosswalk.csv"
    with path.open(encoding="utf-8", newline="") as source:
        return {row["bioguide"]: row["seat_id"] for row in csv.DictReader(source)}


def read_profiles():
    profiles = defaultdict(list)
    with (DATA_DIRECTORY / "observations.csv").open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            if row["scope"] not in ("US House", "US Senate"):
                continue
            if "child" in row["holder"].lower() or any(
                term in row["relation"] for term in ("vehicle", "provider")
            ):
                continue

            observation = Observation(row["entity"], row["holder"], row["source"], row["relation"])
            profile = profiles[row["seat_id"]]
            if observation not in profile:
                profile.append(observation)
    return profiles


def archive_metadata(path, chamber):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    url = f"https://www.govinfo.gov/bulkdata/BILLSTATUS/119/{chamber}/BILLSTATUS-119-{chamber}.zip"
    return {"sha256": digest.hexdigest(), "url": url}


def eligible_bills(path):
    with ZipFile(path) as archive:
        for name in archive.namelist():
            if not name.endswith(".xml"):
                continue
            bill = etree.fromstring(archive.read(name)).find("bill")
            if bill is not None and bill.findtext("introducedDate", "9999") <= AS_OF:
                yield bill


def match_profile(profile, normalized_bill_text, bill_sectors):
    matches = defaultdict(set)
    for observation in profile:
        name = normalize_words(observation.entity)
        if len(name) > 6 and f" {name} " in normalized_bill_text:
            matches[EXACT_NAME].add(observation)

        for sector in bill_sectors:
            company_pattern, _ = SECTOR_RULES[sector]
            if company_pattern.search(observation.entity):
                matches[sector].add(observation)

    return {
        label: [observation._asdict() for observation in sorted(observations)]
        for label, observations in sorted(matches.items())
    }


def add_peer_comparisons(hits, sponsorships):
    # Match peers by the sponsor's chamber and party and exclude their own bills.
    # If a sponsor has multiple party labels, the last archive record supplies the label.
    by_seat = {record.seat: (record.chamber, record.party) for record in sponsorships}
    for hit in hits:
        seat = hit["seat_id"]
        chamber, party = by_seat[seat]
        peers = [
            record for record in sponsorships
            if record.seat != seat and record.chamber == chamber and record.party == party
        ]
        hit["peer_comparison"] = {
            sector: [sum(sector in peer.sectors for peer in peers), len(peers)]
            for sector in hit["matches"]
            if sector != EXACT_NAME
        }


def screen(archive_directory):
    seats = read_seats()
    profiles = read_profiles()
    archive_sources = {}
    totals = Counter()
    stats = defaultdict(Counter)
    sector_counts = defaultdict(Counter)
    sponsorships = []
    hits = []

    for chamber, prefix in (("hr", "H.R."), ("s", "S.")):
        path = archive_directory / f"{chamber}.zip"
        archive_sources[chamber] = archive_metadata(path, chamber)
        for bill in eligible_bills(path):
            title = bill.findtext("title", "")
            titles = [title] + bill.xpath("titles/item/title/text()")
            summaries = bill.xpath("summaries/summary/text/text()")
            searchable = " ".join(
                html.unescape(re.sub("<[^>]+>", " ", text or ""))
                for text in titles + summaries
            )
            normalized_text = f" {normalize_words(searchable)} "
            bill_sectors = {
                sector for sector, (_, bill_pattern) in SECTOR_RULES.items()
                if bill_pattern.search(searchable)
            }
            totals[chamber] += 1
            totals[chamber + "_summary"] += bool(summaries)

            for sponsor in bill.xpath("sponsors/item"):
                seat = seats.get(sponsor.findtext("bioguideId", ""))
                if not seat:
                    continue
                party = sponsor.findtext("party", "?")
                sponsorships.append(Sponsorship(seat, chamber, party, bill_sectors))
                stats[seat]["bills"] += 1
                stats[seat]["with_summary"] += bool(summaries)
                sector_counts[seat].update(bill_sectors)

                matches = match_profile(profiles[seat], normalized_text, bill_sectors)
                if matches:
                    stats[seat]["hits"] += 1
                    hits.append({
                        "seat_id": seat,
                        "bill": f"{prefix} {bill.findtext('number')}",
                        "introduced": bill.findtext("introducedDate"),
                        "title": title,
                        "source": bill.findtext("legislationUrl"),
                        "matches": matches,
                    })

    add_peer_comparisons(hits, sponsorships)
    people = {}
    for seat in seats.values():
        company_labels = {
            re.sub(r"[^a-z0-9]", "", item.entity.lower()) for item in profiles[seat]
        }
        people[seat] = {
            **stats[seat],
            "company_labels_screened": len(company_labels),
            "topic_bills": dict(sector_counts[seat]),
        }

    return {
        "archive": archive_sources,
        "totals": dict(totals),
        "people": people,
        "hits": hits,
        "rules": SECTOR_PATTERNS,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive_directory", type=Path, help="directory containing hr.zip and s.zip")
    result = screen(parser.parse_args().archive_directory)

    output = DATA_DIRECTORY / "legislative-screen.json"
    output.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    hit_seats = {hit["seat_id"] for hit in result["hits"]}
    print(Counter(result["totals"]), len(result["hits"]), len(hit_seats))


if __name__ == "__main__":
    main()
