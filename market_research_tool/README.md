# Market Research Tool

This prototype script collects publicly available information about data masking
solutions and stores it for later review.

## Features
- Scrapes predefined product pages for sentences mentioning use cases,
  differentiators, strategies, and pricing.
- Searches the web for new competing solutions via [SerpAPI](https://serpapi.com).
- Saves results to `market_research.json` and can email a weekly report.

## Requirements
```bash
pip install -r requirements.txt
```

Optional environment variables:
- `SERPAPI_KEY` – API key for SerpAPI (search for new solutions).
- `SMTP_HOST`, `SMTP_USER`, `SMTP_PASS` – credentials to send report email.

## Usage
Run once and send report:
```bash
python market_research.py --once --email you@example.com
```

Run continuously and email weekly:
```bash
python market_research.py --email you@example.com
```

The script is a starting point. Customize `COMPANY_SOURCES`, `KEYWORDS`, and
`SEARCH_TERMS` to suit your research needs and ensure compliance with website
terms of service.
