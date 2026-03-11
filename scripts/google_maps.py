#!/usr/bin/env python3
"""Google Maps Places API CLI — search, details, nearby."""

import argparse
import csv
import json
import os
import sys
import time
import urllib.request
import urllib.parse
from pathlib import Path


def load_api_key():
    key = os.environ.get("GOOGLE_MAPS_API_KEY", "")
    if not key:
        for p in [
            Path.home() / ".config" / "google-maps" / "api-key",
            Path("/mnt/c/Users/Kaleeb/.config/google-maps/api-key"),
        ]:
            if p.exists():
                key = p.read_text().strip()
                break
    if not key:
        print("ERROR: No API key. Set GOOGLE_MAPS_API_KEY or save to ~/.config/google-maps/api-key", file=sys.stderr)
        sys.exit(1)
    return key


BASE = "https://maps.googleapis.com/maps/api/place"
DETAIL_FIELDS = "name,formatted_address,formatted_phone_number,international_phone_number,website,url,rating,user_ratings_total,types,business_status,photos,opening_hours,price_level"


class GoogleMapsClient:
    def __init__(self):
        self.key = load_api_key()

    def _get(self, endpoint, params):
        params["key"] = self.key
        url = f"{BASE}/{endpoint}/json?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode())

    def text_search(self, query, page_token=None):
        params = {"query": query}
        if page_token:
            params["pagetoken"] = page_token
        return self._get("textsearch", params)

    def text_search_all(self, query, limit=60):
        results = []
        token = None
        while len(results) < limit:
            data = self.text_search(query, token)
            if data.get("status") not in ("OK", "ZERO_RESULTS"):
                print(f"API error: {data.get('status')} - {data.get('error_message','')}", file=sys.stderr)
                break
            results.extend(data.get("results", []))
            token = data.get("next_page_token")
            if not token:
                break
            time.sleep(2)  # Google requires delay before using next_page_token
        return results[:limit]

    def place_details(self, place_id, fields=DETAIL_FIELDS):
        return self._get("details", {"place_id": place_id, "fields": fields})

    def nearby_search(self, lat, lng, radius=5000, type_=None, page_token=None):
        params = {"location": f"{lat},{lng}", "radius": radius}
        if type_:
            params["type"] = type_
        if page_token:
            params["pagetoken"] = page_token
        return self._get("nearbysearch", params)


def flatten(place, details=None):
    """Flatten a place result + optional details into a dict."""
    d = {
        "name": place.get("name", ""),
        "place_id": place.get("place_id", ""),
        "address": place.get("formatted_address", ""),
        "rating": place.get("rating", 0),
        "reviews": place.get("user_ratings_total", 0),
        "types": ",".join(place.get("types", [])),
        "business_status": place.get("business_status", ""),
        "photo_count": len(place.get("photos", [])),
        "maps_url": f"https://www.google.com/maps/place/?q=place_id:{place.get('place_id','')}",
    }
    if details and details.get("status") == "OK":
        r = details["result"]
        d["website"] = r.get("website", "")
        d["phone"] = r.get("international_phone_number", r.get("formatted_phone_number", ""))
        d["maps_url"] = r.get("url", d["maps_url"])
        d["photo_count"] = len(r.get("photos", []))
        d["has_website"] = bool(d["website"])
    else:
        d["website"] = ""
        d["phone"] = ""
        d["has_website"] = False
    return d


def output_json(items, file=sys.stdout):
    json.dump(items, file, indent=2, ensure_ascii=False)
    file.write("\n")


def output_csv(items, file=sys.stdout):
    if not items:
        return
    fields = ["name", "rating", "reviews", "phone", "website", "has_website",
              "address", "maps_url", "types", "business_status", "photo_count", "place_id"]
    w = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
    w.writeheader()
    w.writerows(items)


def cmd_search(args):
    client = GoogleMapsClient()
    print(f"Searching: {args.query} (limit {args.limit})...", file=sys.stderr)
    places = client.text_search_all(args.query, limit=args.limit)
    print(f"Found {len(places)} results", file=sys.stderr)

    items = []
    for i, p in enumerate(places):
        details = None
        if args.details:
            print(f"  [{i+1}/{len(places)}] Details: {p.get('name','')}...", file=sys.stderr)
            details = client.place_details(p["place_id"])
            if i % 10 == 9:
                time.sleep(0.5)
        items.append(flatten(p, details))

    if args.no_website_only:
        items = [x for x in items if not x.get("has_website")]
        print(f"Filtered to {len(items)} without websites", file=sys.stderr)

    if args.csv:
        output_csv(items)
    else:
        output_json(items)


def cmd_details(args):
    client = GoogleMapsClient()
    data = client.place_details(args.place_id)
    if data.get("status") == "OK":
        json.dump(data["result"], sys.stdout, indent=2, ensure_ascii=False)
        sys.stdout.write("\n")
    else:
        print(f"Error: {data.get('status')} - {data.get('error_message','')}", file=sys.stderr)
        sys.exit(1)


def cmd_nearby(args):
    parts = args.location.split(",")
    lat, lng = float(parts[0]), float(parts[1])
    client = GoogleMapsClient()
    data = client.nearby_search(lat, lng, radius=args.radius, type_=args.type)
    if data.get("status") in ("OK", "ZERO_RESULTS"):
        places = data.get("results", [])
        items = [flatten(p) for p in places]
        if args.csv:
            output_csv(items)
        else:
            output_json(items)
    else:
        print(f"Error: {data.get('status')}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Google Maps Places API CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    s = sub.add_parser("search", help="Text search for places")
    s.add_argument("query", help="Search query (e.g. 'restaurant in Canggu Bali')")
    s.add_argument("--limit", type=int, default=60, help="Max results (default 60)")
    s.add_argument("--details", action="store_true", help="Fetch full details (website, phone)")
    s.add_argument("--csv", action="store_true", help="Output as CSV")
    s.add_argument("--no-website-only", action="store_true", help="Only show businesses without websites")
    s.set_defaults(func=cmd_search)

    d = sub.add_parser("details", help="Get place details by place_id")
    d.add_argument("place_id", help="Google Maps place_id")
    d.set_defaults(func=cmd_details)

    n = sub.add_parser("nearby", help="Nearby search by lat,lng")
    n.add_argument("location", help="lat,lng (e.g. -8.6478,115.1385)")
    n.add_argument("--radius", type=int, default=5000, help="Radius in meters")
    n.add_argument("--type", help="Place type filter (e.g. restaurant, hotel)")
    n.add_argument("--csv", action="store_true", help="Output as CSV")
    n.set_defaults(func=cmd_nearby)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
