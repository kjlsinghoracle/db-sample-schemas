#!/usr/bin/env python3
"""Simple market research collector.

This script fetches basic information from predefined company websites,
searches for new competing solutions, records the data, and optionally
emails a weekly report.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import smtplib
import time
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
from typing import Dict, List

import requests
import schedule
from bs4 import BeautifulSoup

# Mapping of company name to list of URLs to scrape
COMPANY_SOURCES: Dict[str, List[str]] = {
    "Informatica TDM / Cloud Data Masking": [
        "https://www.informatica.com/products/data-security/test-data-management.html",
    ],
    "Delphix": [
        "https://www.delphix.com/solutions/data-masking",
    ],
    "IBM InfoSphere Optim Data Privacy": [
        "https://www.ibm.com/products/infosphere-optim-data-privacy",
    ],
}

# Keywords used to look for basic insights in the scraped text
KEYWORDS = {
    "use_cases": ["use case", "use cases"],
    "differentiators": ["differentiator", "advantage", "benefit"],
    "market_strategy": ["strategy", "roadmap", "approach"],
    "pricing": ["pricing", "price", "cost"],
}

# Search terms for monitoring new solutions in the market
SEARCH_TERMS = [
    "data masking solution", "test data management cloud", "static data masking",
]

OUTPUT_PATH = Path(__file__).with_name("market_research.json")


def fetch_page(url: str) -> str:
    """Return the raw text of a web page."""
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return response.text
    except Exception as exc:  # pragma: no cover - network failures are ignored
        print(f"Failed to fetch {url}: {exc}")
        return ""


def extract_insights(text: str) -> Dict[str, List[str]]:
    """Extract sentences containing predefined keywords."""
    findings = {k: [] for k in KEYWORDS}
    sentences = re.split(r"(?<=\.)\s+", text)
    for sentence in sentences:
        lower = sentence.lower()
        for key, words in KEYWORDS.items():
            if any(word in lower for word in words):
                findings[key].append(sentence.strip())
    return findings


def collect_company_data(company: str, urls: List[str]) -> Dict[str, object]:
    results = []
    for url in urls:
        html = fetch_page(url)
        if not html:
            continue
        soup = BeautifulSoup(html, "html.parser")
        text = soup.get_text(" ")
        insights = extract_insights(text)
        results.append({"url": url, **insights})
    return {"company": company, "data": results}


def search_for_new_solutions(terms: List[str]) -> List[Dict[str, str]]:
    """Query SerpAPI for new solutions in the market.

    Requires SERPAPI_KEY environment variable.
    """
    api_key = os.environ.get("SERPAPI_KEY")
    if not api_key:
        print("SERPAPI_KEY not set; skipping search for new solutions.")
        return []
    found = []
    for term in terms:
        try:
            params = {"engine": "google", "q": term, "api_key": api_key}
            resp = requests.get("https://serpapi.com/search", params=params, timeout=30)
            data = resp.json()
            for item in data.get("organic_results", []):
                found.append({"term": term, "title": item.get("title"), "link": item.get("link")})
        except Exception as exc:  # pragma: no cover - network failures are ignored
            print(f"Search failed for term '{term}': {exc}")
    return found


def record_data(payload: Dict[str, object]) -> None:
    """Append payload with timestamp to OUTPUT_PATH."""
    previous = []
    if OUTPUT_PATH.exists():
        try:
            previous = json.loads(OUTPUT_PATH.read_text())
        except json.JSONDecodeError:
            pass
    previous.append({"timestamp": datetime.utcnow().isoformat(), **payload})
    OUTPUT_PATH.write_text(json.dumps(previous, indent=2))


def send_email_report(to_email: str) -> None:
    """Send the OUTPUT_PATH file to the given email address.

    Requires SMTP_* environment variables for connection and credentials.
    """
    host = os.environ.get("SMTP_HOST")
    user = os.environ.get("SMTP_USER")
    password = os.environ.get("SMTP_PASS")
    if not (host and user and password):
        print("SMTP credentials not fully provided; skipping email.")
        return

    msg = EmailMessage()
    msg["Subject"] = "Weekly Market Research"
    msg["From"] = user
    msg["To"] = to_email
    msg.set_content("See attached market research report.")
    msg.add_attachment(OUTPUT_PATH.read_bytes(), filename=OUTPUT_PATH.name)

    with smtplib.SMTP_SSL(host) as smtp:
        smtp.login(user, password)
        smtp.send_message(msg)


def job(email: str | None) -> None:
    companies = [
        collect_company_data(company, urls) for company, urls in COMPANY_SOURCES.items()
    ]
    new_solutions = search_for_new_solutions(SEARCH_TERMS)
    record_data({"companies": companies, "new_solutions": new_solutions})
    if email:
        send_email_report(email)


def main() -> None:
    parser = argparse.ArgumentParser(description="Market research collector")
    parser.add_argument("--email", help="email address to send weekly report")
    parser.add_argument(
        "--once", action="store_true", help="run once instead of scheduling weekly",
    )
    args = parser.parse_args()

    if args.once:
        job(args.email)
    else:
        schedule.every().week.do(job, args.email)
        print("Scheduler started; press Ctrl+C to exit.")
        while True:
            schedule.run_pending()
            time.sleep(60)


if __name__ == "__main__":
    main()
