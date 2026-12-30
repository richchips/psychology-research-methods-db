# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""CLI tool for querying the OpenAlex API.

This script provides robust access to the OpenAlex REST API with automatic
pagination handling, rate limit backoffs, and error checking.
"""

# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "polite-http>=0.1.4",
#   "python-dotenv",
# ]
# ///

from __future__ import annotations

import argparse
import json
import logging
import os
import random
import re
import sys
from typing import Any, Sequence
import urllib.parse

import dotenv
from polite_http import http_client

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

BASE_URL = "https://api.openalex.org"
PDF_BASE_URL = "https://content.openalex.org"

_API_CLIENT = http_client.HttpClient(
    BASE_URL,
    qps=10.0,
    referer="https://github.com/google-deepmind/science-skills/tree/main/literature-search-openalex",
)
_PDF_CLIENT = http_client.HttpClient(
    PDF_BASE_URL,
    qps=1.0,
    referer="https://github.com/google-deepmind/science-skills/tree/main/literature-search-openalex",
)


DEFAULT_PER_PAGE = 25
MAX_PER_PAGE = 100
RESOLVE_PER_PAGE = 5
DEFAULT_TIMEOUT_SECS = 30
PDF_TIMEOUT_SECS = 60
MAX_RETRIES = 5
TRUNCATE_LINE_LIMIT = 500

PLAN_UPGRADE_ERROR = "Plan upgrade required"

ENTITY_TYPES = [
    "works",
    "authors",
    "sources",
    "institutions",
    "topics",
    "domains",
    "fields",
    "subfields",
    "sdgs",
    "countries",
    "continents",
    "languages",
    "keywords",
    "publishers",
    "funders",
    "awards",
    "work-types",
    "source-types",
    "institution-types",
    "licenses",
]


def _build_url_with_api_key(url: str, api_key: str | None) -> str:
  if not api_key:
    return url
  separator = "&" if "?" in url else "?"
  return f"{url}{separator}{urllib.parse.urlencode({'api_key': api_key})}"


def _is_plan_upgrade_error(error: http_client.HttpError) -> bool:
  return (
      error.status_code == 429
      and PLAN_UPGRADE_ERROR.lower() in str(error).lower()
  )


def _retry_delay_secs(attempt: int) -> float:
  delay = min(
      http_client.DEFAULT_BACKOFF_BASE_SECS * 2**attempt,
      http_client.DEFAULT_BACKOFF_MAX_SECS,
  )
  return delay + random.uniform(0, http_client.DEFAULT_JITTER_SECS)


def _fetch_api(full_url: str, max_retries: int) -> http_client.HttpResponse:
  attempt = 0
  while True:
    try:
      return _API_CLIENT.fetch(full_url, max_retries=0)
    except http_client.HttpError as e:
      retriable = (
          e.status_code is None
          or e.status_code in _API_CLIENT.retryable_status_codes
      )
      if not retriable or _is_plan_upgrade_error(e) or attempt >= max_retries:
        raise
      reason = f"HTTP {e.status_code}" if e.status_code else "network error"
      delay = _retry_delay_secs(attempt)
      logging.info(
          "OpenAlex request failed (%s); retrying in %.1fs (attempt %d/%d)",
          reason,
          delay,
          attempt + 1,
          max_retries + 1,
      )
      _API_CLIENT.wait(min_sleep=delay)
      attempt += 1


def fetch_with_retry(
    url: str,
    params: dict[str, Any],
    api_key: str | None = None,
    max_retries: int = MAX_RETRIES,
    exit_on_error: bool = True,
    return_headers: bool = False,
) -> dict[str, Any] | None:
  query_string = urllib.parse.urlencode(params, doseq=True)
  full_url = f"{url}?{query_string}" if query_string else url
  full_url = _build_url_with_api_key(full_url, api_key)

  try:
    if url.startswith(PDF_BASE_URL):
      resp = _PDF_CLIENT.fetch(full_url, max_retries=max_retries)
    elif url.startswith(BASE_URL):
      resp = _fetch_api(full_url, max_retries)
    else:
      raise ValueError(f"Unsupported URL base: {url}")
    data = resp.json()
    if return_headers:
      data["_response_headers"] = resp.headers
    return data
  except http_client.HttpError as e:
    if _is_plan_upgrade_error(e):
      logging.error(
          "OpenAlex says this request needs a paid plan (HTTP 429 '%s'), e.g."
          " because it uses a plan-gated filter such as from_created_date."
          " Retrying or adding a free API key will not help; drop that part"
          " of the query or see https://openalex.org/pricing.",
          PLAN_UPGRADE_ERROR,
      )
    elif e.status_code == 429 and not api_key:
      logging.warning(
          "Rate limit hit (429 Too Many Requests). You are currently running "
          "without an API key, which limits API usage. Please provide an API "
          "key via --api-key to increase your limit."
      )
    if e.status_code == 404:
      logging.error(
          "HTTP Error 404: Entity not found at %s. Hint: verify the ID is"
          " correct, or use the 'resolve' command to look it up by name.",
          url,
      )
    else:
      logging.error(
          "HTTP Error %s while fetching %s: %s", e.status_code, url, e
      )
    if exit_on_error:
      sys.exit(1)
    return None


def print_json(data: Any) -> None:
  output = json.dumps(data, indent=2)

  if not sys.stdout.isatty():
    print(output)
    return

  lines = output.splitlines()
  if len(lines) > TRUNCATE_LINE_LIMIT:
    remaining = len(lines) - TRUNCATE_LINE_LIMIT
    print("\n".join(lines[:TRUNCATE_LINE_LIMIT]))
    logging.warning(
        "Output truncated. %d additional lines not shown. Redirect"
        " output to a file if you need the full data.",
        remaining,
    )
  else:
    print(output)


def handle_resolve(args: argparse.Namespace) -> None:
  url = f"{BASE_URL}/{args.entity_type}"
  params = {
      "search": args.query,
      "per_page": max(1, min(args.per_page, MAX_PER_PAGE)),
  }
  data = fetch_with_retry(url, params, api_key=args.api_key)
  if data is None:
    logging.error("No response received from the API.")
    sys.exit(1)

  results = []
  for item in data.get("results", []):
    entry = {
        "id": item.get("id"),
        "display_name": item.get("display_name"),
        "hint": item.get("hint") or item.get("works_count"),
    }
    results.append(entry)
  print_json(results)


_OPENALEX_SHORT_ID_RE = re.compile(r"^[A-Za-z]\d+$")


def _is_valid_entity_id(entity_id: str) -> bool:
  return bool(
      _OPENALEX_SHORT_ID_RE.match(entity_id)
      or entity_id.startswith("https://openalex.org/")
      or entity_id.startswith("https://doi.org/")
  )


def handle_get(args: argparse.Namespace) -> None:
  if not _is_valid_entity_id(args.id):
    logging.error(
        "Invalid entity ID %r. Expected a short ID (e.g. W2741809807),"
        " a full OpenAlex URL, or a DOI URL.",
        args.id,
    )
    sys.exit(1)

  url = f"{BASE_URL}/{args.entity_type}/{args.id}"
  params = {}

  if args.select is not None:
    params["select"] = args.select

  data = fetch_with_retry(url, params, api_key=args.api_key)
  print_json(data)


def _is_valid_pdf(data: bytes) -> bool:
  return data[:5] == b"%PDF-"


def _try_download_url(url: str, output_path: str) -> bool:
  try:
    parsed = urllib.parse.urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    client = http_client.HttpClient(base, qps=1.0)
    data = client.fetch_bytes(url, timeout=PDF_TIMEOUT_SECS)
    if not _is_valid_pdf(data):
      logging.warning(
          "Downloaded content from %s is not a valid PDF (missing %%PDF-"
          " header). Skipping.",
          url,
      )
      return False
    with open(output_path, "wb") as f:
      f.write(data)
    return True
  except http_client.HttpError as e:
    logging.warning("Failed to download from %s: %s", url, e)
    return False


def _try_fallback_locations(
    work_id: str, output_path: str, api_key: str | None
) -> bool:
  logging.info("Checking alternative locations in work metadata...")
  work_url = f"{BASE_URL}/works/{work_id}"
  work_data = fetch_with_retry(
      work_url, {}, api_key=api_key, exit_on_error=False
  )
  if work_data is None:
    logging.error("Failed to fetch work metadata for %s.", work_id)
    return False

  locations = work_data.get("locations", [])
  if not locations and "best_oa_location" in work_data:
    locations = [work_data["best_oa_location"]]

  for loc in locations:
    if loc and loc.get("pdf_url"):
      logging.info("Attempting fallback download from: %s", loc["pdf_url"])
      if _try_download_url(loc["pdf_url"], output_path):
        logging.info("Successfully downloaded PDF from fallback location.")
        return True

  logging.error("No direct PDF download link found in locations.")
  landing_pages = [
      loc.get("landing_page_url")
      for loc in locations
      if loc and loc.get("landing_page_url")
  ]
  if landing_pages:
    logging.info("Alternative Landing Pages to check manually:")
    for page_url in landing_pages:
      logging.info("  - %s", page_url)
  return False


def handle_download_pdf(args: argparse.Namespace) -> None:
  url = f"{PDF_BASE_URL}/works/{args.id}.pdf"
  fetch_url = _build_url_with_api_key(url, args.api_key)

  logging.info("Downloading PDF for %s to %s", args.id, args.output)
  try:
    data = _PDF_CLIENT.fetch_bytes(fetch_url, timeout=PDF_TIMEOUT_SECS)
    if not _is_valid_pdf(data):
      logging.warning(
          "Content server returned non-PDF content (missing %%PDF- header)."
      )
    else:
      with open(args.output, "wb") as f:
        f.write(data)
      logging.info("Successfully downloaded PDF to %s", args.output)
      return
  except http_client.HttpError as e:
    if e.status_code == 401:
      logging.warning(
          "The OpenAlex content server requires an API key (HTTP 401)."
          " Trying fallback locations from work metadata..."
      )
    elif e.status_code == 404:
      logging.warning("PDF not found on OpenAlex content server (404).")
    else:
      logging.warning("Failed to download PDF from primary server: %s", e)
  except OSError as e:
    logging.warning("Network error downloading PDF: %s", e)

  if _try_fallback_locations(args.id, args.output, args.api_key):
    return

  logging.error(
      "Could not download PDF for %s. The OpenAlex content server requires an"
      " API key; if none is set, provide one via --api-key or"
      " OPENALEX_API_KEY.",
      args.id,
  )
  sys.exit(1)


def handle_filter(args: argparse.Namespace) -> None:
  if args.sample is not None and args.sort is not None:
    logging.warning(
        "--sort is ignored when --sample is used. OpenAlex returns random"
        " results regardless of sort order."
    )

  url = f"{BASE_URL}/{args.entity_type}"

  optional_params = [
      "search",
      "filter",
      "group_by",
      "sample",
      "seed",
      "select",
  ]
  params = {
      k: getattr(args, k)
      for k in optional_params
      if getattr(args, k) is not None
  }
  if args.sort is not None and args.sample is None:
    params["sort"] = args.sort

  if args.group_by is None and args.sample is None:
    params["per_page"] = max(1, min(args.per_page, MAX_PER_PAGE))
    params["page"] = args.page

  data = fetch_with_retry(url, params, api_key=args.api_key)
  print_json(data)


def handle_rate_limit(args: argparse.Namespace) -> None:
  url = f"{BASE_URL}/works"
  data = fetch_with_retry(
      url, {"per_page": 1}, api_key=args.api_key, return_headers=True
  )
  if data is None:
    logging.error("Could not fetch rate limit information from the API.")
    sys.exit(1)

  headers = {k.lower(): v for k, v in data.pop("_response_headers", {}).items()}
  limit_val = headers.get("x-ratelimit-limit")
  remaining_val = headers.get("x-ratelimit-remaining")
  reset_val = headers.get("x-ratelimit-reset")
  limit_usd_val = headers.get("x-ratelimit-limit-usd")
  remaining_usd_val = headers.get("x-ratelimit-remaining-usd")

  limits: dict[str, Any] = {
      "authenticated": bool(args.api_key),
      "x-ratelimit-limit": limit_val,
      "x-ratelimit-remaining": remaining_val,
      "x-ratelimit-reset": reset_val,
  }
  if limit_usd_val is not None:
    limits["x-ratelimit-limit-usd"] = limit_usd_val
  if remaining_usd_val is not None:
    limits["x-ratelimit-remaining-usd"] = remaining_usd_val
  notice = data.get("meta", {}).get("notice")
  if notice:
    limits["notice"] = notice

  if not args.api_key:
    logging.warning(
        "No API key set; limits reflect the shared keyless per-IP budget."
        " Provide an API key via --api-key or OPENALEX_API_KEY for a dedicated"
        " daily budget and higher rate limits."
    )
  elif limit_val is None and remaining_val is None:
    logging.warning("Rate limit headers were not returned by the API.")

  print_json({"rate_limits": limits})


def main(argv: Sequence[str]) -> None:
  dotenv.load_dotenv(os.path.expanduser("~/.env"))
  parser = argparse.ArgumentParser(description="OpenAlex API CLI Utility")

  parser.add_argument(
      "--api-key",
      type=str,
      default=os.environ.get("OPENALEX_API_KEY"),
      help="Optional OpenAlex API key.",
  )

  subparsers = parser.add_subparsers(dest="command", required=True)

  parser_resolve = subparsers.add_parser(
      "resolve", help="Resolve an entity name to its OpenAlex ID"
  )
  parser_resolve.add_argument("entity_type", choices=ENTITY_TYPES)
  parser_resolve.add_argument("query", help="Name or part of the name to search for")
  parser_resolve.add_argument(
      "--per-page",
      type=int,
      default=RESOLVE_PER_PAGE,
      help=f"Number of candidates to return (default: {RESOLVE_PER_PAGE})",
  )
  parser_resolve.set_defaults(func=handle_resolve)

  parser_get = subparsers.add_parser("get", help="Get a single entity by its ID")
  parser_get.add_argument("entity_type", choices=ENTITY_TYPES)
  parser_get.add_argument("id", help="The OpenAlex ID (e.g., W2741809807)")
  parser_get.add_argument("--select", type=str, help="Limit returned fields")
  parser_get.set_defaults(func=handle_get)

  parser_pdf = subparsers.add_parser("download-pdf", help="Download PDF for a work")
  parser_pdf.add_argument("id", help="The OpenAlex Work ID")
  parser_pdf.add_argument("output", help="Output file path")
  parser_pdf.set_defaults(func=handle_download_pdf)

  parser_filter = subparsers.add_parser("filter", help="Filter and search entities")
  parser_filter.add_argument("entity_type", choices=ENTITY_TYPES)
  parser_filter.add_argument("--search", type=str, help="Full-text search query")
  parser_filter.add_argument("--filter", type=str, help="Filter string")
  parser_filter.add_argument("--sort", type=str, help="Sort string")
  parser_filter.add_argument("--group-by", type=str, help="Group results by a field")
  parser_filter.add_argument(
      "--per-page",
      type=int,
      default=DEFAULT_PER_PAGE,
      help=f"Results per page (max {MAX_PER_PAGE}, default: {DEFAULT_PER_PAGE})",
  )
  parser_filter.add_argument("--page", type=int, default=1, help="Page number")
  parser_filter.add_argument("--sample", type=int, help="Number of random samples")
  parser_filter.add_argument("--seed", type=int, help="Seed for random sampling")
  parser_filter.add_argument("--select", type=str, help="Limit returned fields")
  parser_filter.set_defaults(func=handle_filter)

  parser_rate_limit = subparsers.add_parser("rate-limit", help="Check rate limits")
  parser_rate_limit.set_defaults(func=handle_rate_limit)

  args = parser.parse_args(argv[1:])
  args.func(args)


if __name__ == "__main__":
  main(sys.argv)
