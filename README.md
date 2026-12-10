# Arkham Scanner

Python CLI that pulls address intelligence from the Arkham API, flags suspicious addresses
using configurable keywords and filters, enriches the results, and stores them in Supabase.

## Features

- Historical scans in 7-day windows across both Arkham feeds
- Address updates and single-address enrichment
- Filters by chain, category, entity type and page limit
- Dry-run mode and optional exports
- Supabase persistence
- Configurable suspicious keywords and chain mapping

## Stack

Python 3.10+, `requests`, `python-dotenv`, `rich`, `supabase`.

## Setup

```bash
pip install -e .
cp .env.example .env
# Add your Arkham and Supabase credentials to .env
```

## Usage

```bash
# Historical scan from a date (7-day windows, both feeds)
python main.py --historical 2025-01-01

# Scan since a specific timestamp
python main.py --since 2025-01-01T00:00:00Z

# Address updates
python main.py --addresses --since 2025-01-01T00:00:00Z

# Enrich a single address
python main.py --enrich 0x1234...

# Discover only, without writing to Supabase
python main.py --dry-run --since 2025-01-01T00:00:00Z
```

Optional flags: `--chain`, `--category`, `--entity-type`, `--max-pages`, `--no-export`.

## Configuration

Edit `src/config.py` to adjust filters, suspicious keywords and the chain mapping.

## Project structure

```
main.py           # CLI entry point
src/client.py     # Arkham API client
src/scanner.py    # Scan orchestration
src/db.py         # Supabase persistence
src/exporters.py  # Export helpers
src/models.py     # Data models
src/config.py     # Filters and configuration
```
