#!/usr/bin/env python3
"""Bali Business Lead Generator — finds businesses without websites for web design outreach."""

import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

# Import GoogleMapsClient from sibling module
sys.path.insert(0, str(Path(__file__).parent))
from google_maps import GoogleMapsClient, flatten

# --- Configuration ---

AREAS = {
    "canggu":   ("-8.6478,115.1385", 5000),
    "kuta":     ("-8.7180,115.1690", 5000),
    "uluwatu":  ("-8.8291,115.0849", 5000),
    "seminyak": ("-8.6880,115.1575", 4000),
    "ubud":     ("-8.5069,115.2625", 5000),
    "sanur":    ("-8.6882,115.2631", 5000),
    "jimbaran": ("-8.7900,115.1600", 4000),
    "nusadua":  ("-8.8000,115.2300", 4000),
    "denpasar": ("-8.6500,115.2167", 5000),
    "legian":   ("-8.7050,115.1670", 3000),
}

# Categories ordered by: likelihood of needing a website * willingness to pay
CATEGORIES = {
    "hotel":          {"queries": ["boutique hotel", "villa rental", "guest house", "resort"], "weight": 1.3},
    "restaurant":     {"queries": ["restaurant", "fine dining", "cafe"], "weight": 1.0},
    "spa":            {"queries": ["spa", "massage", "wellness center", "beauty salon"], "weight": 1.2},
    "tour":           {"queries": ["tour operator", "surf school", "diving center", "adventure activity"], "weight": 1.15},
    "wedding":        {"queries": ["wedding planner", "wedding venue", "event venue", "photographer"], "weight": 1.25},
    "health":         {"queries": ["dental clinic", "medical clinic"], "weight": 1.2},
    "fitness":        {"queries": ["yoga studio", "gym fitness", "crossfit"], "weight": 1.0},
    "retail":         {"queries": ["boutique shop", "jewelry store", "art gallery", "tailor"], "weight": 1.1},
    "service":        {"queries": ["coworking space", "laundry service", "motorbike rental", "car rental"], "weight": 0.9},
    "food":           {"queries": ["warung", "bakery", "juice bar", "brunch"], "weight": 0.85},
}


def score_lead(biz, cat_weight=1.0):
    """Score a business 0-100 for lead quality."""
    s = 0
    reviews = biz.get("reviews", 0)
    if reviews >= 500: s += 40
    elif reviews >= 200: s += 32
    elif reviews >= 100: s += 24
    elif reviews >= 50: s += 18
    elif reviews >= 20: s += 12
    elif reviews >= 10: s += 6

    rating = biz.get("rating", 0)
    if rating >= 4.5: s += 25
    elif rating >= 4.0: s += 20
    elif rating >= 3.5: s += 12
    elif rating >= 3.0: s += 6

    if biz.get("photo_count", 0) >= 5: s += 15
    elif biz.get("photo_count", 0) >= 1: s += 8

    if biz.get("phone"): s += 10

    s += int(10 * cat_weight)
    return min(s, 100)


def load_progress(progress_file):
    """Load previously fetched place_ids from progress file."""
    if progress_file.exists():
        with open(progress_file) as f:
            data = json.load(f)
        return set(data.get("fetched_ids", [])), data.get("leads", [])
    return set(), []


def save_progress(progress_file, fetched_ids, leads):
    """Save progress for resume capability."""
    with open(progress_file, "w") as f:
        json.dump({"fetched_ids": list(fetched_ids), "leads": leads}, f)


def run(args):
    client = GoogleMapsClient()

    areas = args.areas.split(",") if args.areas else list(AREAS.keys())
    categories = args.categories.split(",") if args.categories else list(CATEGORIES.keys())
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    progress_file = output_path.with_suffix(".progress.json")

    # Resume support
    fetched_ids, existing_leads = set(), []
    if args.resume and progress_file.exists():
        fetched_ids, existing_leads = load_progress(progress_file)
        print(f"Resuming: {len(fetched_ids)} place_ids already fetched, {len(existing_leads)} leads", file=sys.stderr)

    all_places = {}  # place_id -> place data
    api_calls = 0

    # Phase 1: Text Search across all areas and categories
    print(f"\n{'='*60}", file=sys.stderr)
    print(f"BALI LEAD GENERATOR", file=sys.stderr)
    print(f"Areas: {', '.join(areas)}", file=sys.stderr)
    print(f"Categories: {', '.join(categories)}", file=sys.stderr)
    print(f"Output: {output_path}", file=sys.stderr)
    print(f"{'='*60}\n", file=sys.stderr)

    print(f"--- Phase 1: Searching ---\n", file=sys.stderr)

    for area in areas:
        if area not in AREAS:
            print(f"  Unknown area: {area}, skipping", file=sys.stderr)
            continue

        print(f"  [{area.upper()}]", file=sys.stderr)

        for cat_name in categories:
            if cat_name not in CATEGORIES:
                continue
            cat = CATEGORIES[cat_name]
            for query in cat["queries"]:
                search_term = f"{query} in {area} Bali"
                if args.verbose:
                    print(f"    {search_term}...", end=" ", file=sys.stderr, flush=True)

                try:
                    places = client.text_search_all(search_term, limit=60)
                    api_calls += 1
                except Exception as e:
                    if args.verbose:
                        print(f"[ERROR: {e}]", file=sys.stderr)
                    continue

                new = 0
                for p in places:
                    pid = p.get("place_id")
                    if pid and pid not in all_places:
                        all_places[pid] = {**flatten(p), "category": cat_name, "area": area, "cat_weight": cat["weight"]}
                        new += 1

                if args.verbose:
                    print(f"[{len(places)} found, {new} new]", file=sys.stderr)

                # Rate limit
                if api_calls % 15 == 0:
                    time.sleep(1)

    print(f"\n  Total unique businesses: {len(all_places)}", file=sys.stderr)

    # Phase 2: Get details for top businesses by review count
    sorted_places = sorted(all_places.values(), key=lambda x: x.get("reviews", 0), reverse=True)
    # Only fetch details for businesses we haven't already fetched
    to_fetch = [p for p in sorted_places if p["place_id"] not in fetched_ids]
    max_fetch = min(len(to_fetch), args.max_details)

    print(f"\n--- Phase 2: Enriching top {max_fetch} businesses ---\n", file=sys.stderr)

    enriched = list(existing_leads)  # Start with any resumed leads
    detail_count = 0

    for p in to_fetch[:max_fetch]:
        pid = p["place_id"]
        if args.verbose:
            print(f"  [{detail_count+1}/{max_fetch}] {p['name']} ({p['reviews']} reviews)...", end=" ", file=sys.stderr, flush=True)

        try:
            details = client.place_details(pid)
            api_calls += 1
            detail_count += 1
        except Exception as e:
            if args.verbose:
                print(f"[ERROR: {e}]", file=sys.stderr)
            continue

        if details.get("status") == "OK":
            result = details["result"]
            p["website"] = result.get("website", "")
            p["phone"] = result.get("international_phone_number", result.get("formatted_phone_number", ""))
            p["maps_url"] = result.get("url", p.get("maps_url", ""))
            p["photo_count"] = len(result.get("photos", []))
            p["has_website"] = bool(p["website"])

            status = "HAS SITE" if p["has_website"] else "NO SITE"
            if args.verbose:
                print(f"[{status}]", file=sys.stderr)

            enriched.append(p)
            fetched_ids.add(pid)
        elif details.get("status") == "OVER_QUERY_LIMIT":
            print(f"\n  Rate limited! Waiting 10s...", file=sys.stderr)
            time.sleep(10)
        else:
            if args.verbose:
                print(f"[{details.get('status')}]", file=sys.stderr)

        # Rate limit + progress save
        if detail_count % 10 == 0:
            time.sleep(0.5)
            save_progress(progress_file, fetched_ids, enriched)

    # Final progress save
    save_progress(progress_file, fetched_ids, enriched)

    # Phase 3: Filter and score
    print(f"\n--- Phase 3: Filtering and scoring ---\n", file=sys.stderr)

    leads = [
        b for b in enriched
        if not b.get("has_website")
        and b.get("business_status", "") == "OPERATIONAL"
        and b.get("reviews", 0) >= args.min_reviews
    ]

    for lead in leads:
        lead["priority_score"] = score_lead(lead, lead.get("cat_weight", 1.0))

    leads.sort(key=lambda x: x["priority_score"], reverse=True)

    # Phase 4: Output CSV
    fieldnames = [
        "priority_score", "name", "category", "area", "rating", "reviews",
        "phone", "photo_count", "address", "maps_url",
        "business_status", "types", "place_id"
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(leads)

    # Also write all enriched (including those with websites) for reference
    all_path = output_path.with_name(output_path.stem + "_all" + output_path.suffix)
    for b in enriched:
        b["priority_score"] = score_lead(b, b.get("cat_weight", 1.0))
    enriched.sort(key=lambda x: x.get("priority_score", 0), reverse=True)
    with open(all_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames + ["website", "has_website"], extrasaction="ignore")
        w.writeheader()
        w.writerows(enriched)

    # Summary
    print(f"{'='*60}", file=sys.stderr)
    print(f"DONE!", file=sys.stderr)
    print(f"", file=sys.stderr)
    print(f"  Total businesses found:  {len(all_places)}", file=sys.stderr)
    print(f"  Details fetched:         {len(enriched)}", file=sys.stderr)
    print(f"  WITHOUT websites:        {len(leads)}", file=sys.stderr)
    print(f"  WITH websites:           {len(enriched) - len(leads)}", file=sys.stderr)
    print(f"  API calls:               {api_calls}", file=sys.stderr)
    print(f"", file=sys.stderr)
    print(f"  Leads CSV:    {output_path}", file=sys.stderr)
    print(f"  All CSV:      {all_path}", file=sys.stderr)
    print(f"{'='*60}\n", file=sys.stderr)

    # Top 10 leads
    if leads:
        print(f"TOP 10 LEADS:\n", file=sys.stderr)
        for i, b in enumerate(leads[:10], 1):
            print(f"  {i:2d}. [{b['priority_score']:3d}] {b['name']}", file=sys.stderr)
            print(f"      {b['category']} | {b['area']} | {b['rating']} | {b['reviews']} reviews | {b.get('photo_count',0)} photos", file=sys.stderr)
            print(f"      Phone: {b.get('phone','N/A')}", file=sys.stderr)
            print(f"      Maps:  {b['maps_url']}", file=sys.stderr)
            print(f"", file=sys.stderr)

    # Optional: Upload to Google Sheets
    if args.sheets:
        upload_to_sheets(args.sheets, leads, fieldnames)


def upload_to_sheets(title, leads, fieldnames):
    """Upload leads to Google Sheets via gw CLI."""
    import subprocess

    print(f"\nUploading to Google Sheets: {title}...", file=sys.stderr)

    # Create spreadsheet
    result = subprocess.run(
        ["gw", "--cli", "create_spreadsheet", "--args",
         json.dumps({"user_google_email": "calebdanemusic@gmail.com", "title": title})],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print(f"  Failed to create sheet: {result.stderr}", file=sys.stderr)
        return

    try:
        sheet_data = json.loads(result.stdout)
        sheet_id = sheet_data.get("spreadsheet_id") or sheet_data.get("spreadsheetId", "")
    except (json.JSONDecodeError, KeyError):
        # Try to extract from output
        for line in result.stdout.split("\n"):
            if "spreadsheet" in line.lower() and "/" in line:
                sheet_id = line.split("/")[-1].strip()
                break
        else:
            print(f"  Could not parse sheet ID from: {result.stdout[:200]}", file=sys.stderr)
            return

    # Build values array: header + data rows
    values = [fieldnames]
    for lead in leads[:500]:  # Cap at 500 rows
        values.append([str(lead.get(f, "")) for f in fieldnames])

    # Write data (CRITICAL: range_name, NOT range — wrong name silently fails)
    result = subprocess.run(
        ["gw", "--cli", "modify_sheet_values", "--args",
         json.dumps({
             "user_google_email": "calebdanemusic@gmail.com",
             "spreadsheet_id": sheet_id,
             "range_name": "Sheet1!A1",
             "values": values,
         })],
        capture_output=True, text=True
    )
    if result.returncode == 0:
        # Verify data was actually written (gw can return success with wrong params)
        verify = subprocess.run(
            ["gw", "--cli", "read_sheet_values", "--args",
             json.dumps({
                 "user_google_email": "calebdanemusic@gmail.com",
                 "spreadsheet_id": sheet_id,
                 "range_name": "Sheet1!A1:B3",
             })],
            capture_output=True, text=True
        )
        if "No data found" in (verify.stdout + verify.stderr):
            print(f"  WARNING: Write appeared to succeed but sheet is empty!", file=sys.stderr)
        else:
            print(f"  Uploaded {len(leads)} leads to Google Sheets (verified)", file=sys.stderr)
            print(f"  URL: https://docs.google.com/spreadsheets/d/{sheet_id}", file=sys.stderr)
    else:
        print(f"  Failed to write data: {result.stderr}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Bali Business Lead Generator")
    parser.add_argument("--areas", help=f"Comma-separated areas (default: all). Options: {','.join(AREAS.keys())}")
    parser.add_argument("--categories", help=f"Comma-separated categories. Options: {','.join(CATEGORIES.keys())}")
    parser.add_argument("--min-reviews", type=int, default=10, help="Minimum reviews to include (default 10)")
    parser.add_argument("--max-details", type=int, default=300, help="Max detail lookups (default 300)")
    parser.add_argument("--output", default="/tmp/bali-leads.csv", help="Output CSV path")
    parser.add_argument("--sheets", help="Upload to Google Sheets with this title")
    parser.add_argument("--resume", action="store_true", help="Resume from previous progress")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    args = parser.parse_args()
    run(args)


if __name__ == "__main__":
    main()
