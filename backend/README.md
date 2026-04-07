# Smart Expense Tracker (Backend)

Backend for a mobile expense tracker that:
- Ingests **SMS text**
- Extracts **amount**, **merchant**, **transaction type** (debit/credit)
- Auto-categorizes (food, travel, shopping, etc.)
- Stores optional **lat/lng** using **PostgreSQL + PostGIS**
- Serves **map-ready** data (markers + heat points) and **insights**

## Structure

- `app/main.py`: FastAPI app + routers
- `app/nlp/extractor.py`: SMS parsing (rules-based, fast)
- `app/services/categorizer.py`: categorization rules
- `app/services/location.py`: location inference hook (merchant→lat/lng map)
- `app/db/models.py`: Postgres/PostGIS transaction model
- `app/crud.py`: DB operations + analytics queries

## Run locally

1) Create a Postgres database with PostGIS enabled, then set `DATABASE_URL`.

2) Install dependencies:

```bash
pip install -r requirements.txt
```

3) Start API:

```bash
uvicorn app.main:app --reload --port 8000
```

Health check at `GET /health`.

## API endpoints

- `POST /ingest/sms`: ingest SMS and store transaction
- `GET /transactions`: list transactions
- `GET /transactions/map/markers`: map markers (last N days)
- `GET /transactions/map/heat`: heatmap points (aggregated)
- `GET /insights`: spending insights (last N days)

## Improvements to add next

- Use **Alembic migrations** (instead of `db_auto_create`)
- Add a transformer NER model for better merchant extraction
- Add reverse-geocoding (OSM/Nominatim) to map lat/lng → locality
- Add merchant normalization + fuzzy matching
- Add duplicate detection (hash by sender+amount+time window)

